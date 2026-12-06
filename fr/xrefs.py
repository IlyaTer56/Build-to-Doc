"""Ссылки внутри машинного кода libil2cpp.so (ARM64).

У обфусцированного метода нет понятного имени, зато видно, какие строки
он использует и какие методы вызывает. Здесь мы без дизассемблера
(быстро, через numpy) находим в коде три вида ссылок:

* метод -> строковый литерал (пара инструкций ADRP + LDR на слот литерала);
* метод -> тип/метод из метаданных (такая же пара на слот Class$/Method$);
* метод -> вызываемый метод (инструкции BL и B на начало другого метода).

Адреса слотов и начал методов берём из script.json от Il2CppDumper.
"""
import struct

import numpy as np


def _exec_segment(path):
    """Читает исполняемый LOAD-сегмент ELF64: (vaddr, bytes)."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"\x7fELF" or data[4] != 2:
        raise ValueError("Ожидался 64-битный ELF (arm64-v8a)")
    e_phoff = struct.unpack_from("<Q", data, 0x20)[0]
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 0x36)
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        p_type, p_flags, p_offset, p_vaddr, _, p_filesz = struct.unpack_from("<IIQQQQ", data, off)
        if p_type == 1 and (p_flags & 1):  # PT_LOAD + исполняемый
            start = p_offset - (p_offset % 4)
            vaddr = p_vaddr - (p_offset % 4)
            return vaddr, data[start:p_offset + p_filesz]
    raise ValueError("Не найден исполняемый сегмент")


def _relative_relocs(path):
    """Таблица R_AARCH64_RELATIVE: адрес ячейки (GOT и т.п.) -> адрес, на который она указывает.
    Код с -fPIC обращается к слотам не напрямую, а через такие ячейки."""
    with open(path, "rb") as f:
        data = f.read()
    shoff = struct.unpack_from("<Q", data, 0x28)[0]
    shentsize, shnum = struct.unpack_from("<HH", data, 0x3A)
    offs, adds = [], []
    for i in range(shnum):
        sh = struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * shentsize)
        if sh[1] == 4:  # SHT_RELA
            a = np.frombuffer(data[sh[4]:sh[4] + sh[5] // 24 * 24], dtype="<u8").reshape(-1, 3).astype(np.int64)
            rel = a[(a[:, 1] & 0xFFFFFFFF) == 1027]
            offs.append(rel[:, 0])
            adds.append(rel[:, 2])
    if not offs:
        return np.array([], dtype=np.int64), np.array([], dtype=np.int64)
    o, a = np.concatenate(offs), np.concatenate(adds)
    order = np.argsort(o)
    return o[order], a[order]


def scan(so_path, method_addrs, slot_addrs, window=8):
    """method_addrs: отсортированный массив адресов начала методов.
    slot_addrs: dict адрес_слота -> id (литерал или метаданные).
    Возвращает (slot_refs, calls) — множества пар (адрес_метода, id/адрес_цели).
    """
    vaddr, seg = _exec_segment(so_path)
    w = np.frombuffer(seg[: len(seg) // 4 * 4], dtype="<u4").astype(np.int64)
    pc = vaddr + 4 * np.arange(len(w), dtype=np.int64)
    maddrs = np.asarray(method_addrs, dtype=np.int64)

    def owner(pcs):
        i = np.searchsorted(maddrs, pcs, side="right") - 1
        ok = i >= 0
        return maddrs[np.clip(i, 0, None)], ok

    # --- ADRP + LDR -> слоты литералов и метаданных
    adrp = np.nonzero((w & 0x9F000000) == 0x90000000)[0]
    aw = w[adrp]
    imm = (((aw >> 5) & 0x7FFFF) << 2) | ((aw >> 29) & 3)
    imm = np.where(imm & (1 << 20), imm - (1 << 21), imm)
    page = (pc[adrp] & ~0xFFF) + imm * 4096
    rd = aw & 31
    slot_keys = np.fromiter(slot_addrs.keys(), dtype=np.int64)
    rel_off, rel_add = _relative_relocs(so_path)
    slot_refs = set()
    alive = np.ones(len(adrp), dtype=bool)
    for k in range(1, window + 1):
        j = adrp + k
        valid = j < len(w)
        j = j[valid]
        w2 = w[j]
        same_reg = ((w2 >> 5) & 31) == rd[valid]
        is_ldr = ((w2 & 0xFFC00000) == 0xF9400000) & same_reg
        is_add = ((w2 & 0xFF800000) == 0x91000000) & same_reg
        tgt = np.where(is_ldr, page[valid] + ((w2 >> 10) & 0xFFF) * 8, page[valid] + ((w2 >> 10) & 0xFFF))
        # A page register must still contain the ADRP result. The old scanner
        # reused it after LDR/ADD/calls, inventing unrelated string references.
        same_owner = np.searchsorted(maddrs, pc[adrp[valid]], side='right') == np.searchsorted(maddrs, pc[j], side='right')
        use = (is_ldr | is_add) & alive[valid] & same_owner
        # косвенно: ячейка GOT, в которой лежит адрес слота
        if len(rel_off):
            i = np.clip(np.searchsorted(rel_off, tgt), 0, len(rel_off) - 1)
            via_got = is_ldr & (rel_off[i] == tgt)
            tgt = np.where(via_got, rel_add[i], tgt)
        hit = use & np.isin(tgt, slot_keys)
        own, ok = owner(pc[adrp[valid]][hit])
        for m, t in zip(own[ok].tolist(), tgt[hit][ok].tolist()):
            slot_refs.add((m, slot_addrs[t]))
        # Conservative def/use barrier: may miss unusual instruction sequences,
        # but never reuse an overwritten base. B/BL/conditional branches also
        # end this straight-line evidence window.
        writes_base = (w2 & 31) == rd[valid]
        branch = ((w2 & 0x7C000000) == 0x14000000) | ((w2 & 0xFF000010) == 0x54000000) | ((w2 & 0x7E000000) == 0x34000000) | ((w2 & 0x7E000000) == 0x36000000) | ((w2 & 0xFE000000) == 0xD6000000)
        alive[valid] &= ~(writes_base | branch)

    # --- BL / B на начало другого метода -> граф вызовов
    br = np.nonzero(((w & 0xFC000000) == 0x94000000) | ((w & 0xFC000000) == 0x14000000))[0]
    bw = w[br]
    off = bw & 0x3FFFFFF
    off = np.where(off & (1 << 25), off - (1 << 26), off)
    tgt = pc[br] + off * 4
    is_start = np.isin(tgt, maddrs)
    own, ok = owner(pc[br][is_start])
    tg = tgt[is_start][ok]
    own = own[ok]
    calls = set(p for p in zip(own.tolist(), tg.tolist()) if p[0] != p[1])
    return slot_refs, calls
