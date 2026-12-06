"""Unity-ассеты из APK через UnityPy.

Собираем то, что помогает связать экран из видео с кодом:
* иерархию интерфейса: путь объекта (Dialog/Content/BtnBuy) и скрипты на нём;
* читаемые строки внутри компонентов (ключи локализации ^dlgBuy^, тексты-заглушки,
  имена обработчиков кнопок OnBuyClick);
* текстовые ассеты (конфиги, локализация): сохраняем в файлы и помечаем,
  читаются ли они как текст или зашифрованы.
"""
import base64
import math
import os
import re
import hashlib
from collections import Counter

import UnityPy
from .decoders import decode_asset

PRINTABLE = re.compile(rb"[\x20-\x7e]{4,}")


def _entropy(b: bytes) -> float:
    if not b:
        return 0.0
    c = Counter(b[:65536])
    n = sum(c.values())
    return -sum(v / n * math.log2(v / n) for v in c.values())


def classify_text(b: bytes) -> str:
    """Entropy alone cannot distinguish encryption from compression."""
    if b.startswith((b'BZh', b'\x1f\x8b')):
        return 'compressed'
    head = b[:4096]
    try:
        import codecs
        s = codecs.getincrementaldecoder('utf-8')().decode(head, final=len(b) <= 4096)
        printable = sum(ch.isprintable() or ch in "\r\n\t" for ch in s) / max(1, len(s))
        if printable > 0.97:
            stripped = re.sub(r"\s", "", s)
            if re.fullmatch(r"[A-Za-z0-9+/=]{64,}", stripped):
                try:
                    raw = base64.b64decode(re.sub(r"\s", "", b.decode("ascii", "ignore")) + "==")
                    if _entropy(raw) > 7.5:
                        return "encoded_unknown"
                except Exception:
                    pass
            return "text"
    except UnicodeDecodeError:
        pass
    return "opaque" if _entropy(head) > 7.5 else "binary"


def _go_path(go, key, cache):
    """Путь объекта в иерархии: Root/Child/Leaf. key — (файл, path_id) объекта."""
    if key in cache:
        return cache[key]
    names = [go.m_Name]
    try:
        tr = None
        for comp in go.m_Component:
            ptr = comp.component if hasattr(comp, "component") else comp[1]
            if ptr.type.name in ("Transform", "RectTransform"):
                tr = ptr.read()
                break
        depth = 0
        while tr is not None and tr.m_Father and tr.m_Father.path_id and depth < 30:
            tr = tr.m_Father.read()
            names.append(tr.m_GameObject.read().m_Name)
            depth += 1
    except Exception:
        pass
    path = "/".join(reversed(names))
    cache[key] = path
    return path


def extract(data_dir, out_dir, decoder=None):
    """Возвращает dict со списками ui_components и text_assets."""
    env = UnityPy.load(data_dir)
    os.makedirs(out_dir, exist_ok=True)
    ui, texts, seen = [], [], Counter()
    path_cache = {}
    used_files = set()
    for obj in env.objects:
        t = obj.type.name
        if t == "MonoBehaviour":
            try:
                mb = obj.read(check_read=False)
                sc = mb.m_Script.read() if mb.m_Script else None
                go = mb.m_GameObject.read() if mb.m_GameObject else None
            except Exception:
                continue
            raw = obj.get_raw_data()
            strings = sorted({m.group().decode() for m in PRINTABLE.finditer(raw)})
            ui.append({
                "script": sc.m_ClassName if sc else "",
                "namespace": sc.m_Namespace if sc else "",
                "path": _go_path(go, (obj.assets_file.name, mb.m_GameObject.path_id), path_cache) if go else "",
                "file": obj.assets_file.name,
                "strings": strings,
            })
        elif t == "TextAsset":
            try:
                d = obj.read()
            except Exception:
                continue
            s = d.m_Script
            b = s.encode("utf-8", "surrogateescape") if isinstance(s, str) else bytes(s)
            seen[d.m_Name] += 1
            fn = d.m_Name if seen[d.m_Name] == 1 else f"{d.m_Name}__{seen[d.m_Name]}"
            fn = re.sub(r"[^\w.\-]", "_", fn)
            if fn in ('', '.', '..'):
                fn = 'asset'
            base = fn
            suffix = 2
            while fn in used_files:
                fn = f'{base}__{suffix}'
                suffix += 1
            used_files.add(fn)
            with open(os.path.join(out_dir, fn), "wb") as f:
                f.write(b)
            t = {"name": d.m_Name, "file": fn, "size": len(b), "status": classify_text(b),
                 "source_asset": obj.assets_file.name, "path_id": obj.path_id,
                 "source_sha256": hashlib.sha256(b).hexdigest(), "codec": None, "decoded_file": None}
            result = decode_asset(b, decoder)
            if result:
                decoded, codec = result
                t['codec'] = codec
                t['status'] = 'text'
                if codec != 'plain':
                    decoded_dir = os.path.join(os.path.dirname(out_dir), 'decoded_assets')
                    os.makedirs(decoded_dir, exist_ok=True)
                    with open(os.path.join(decoded_dir, fn), 'wb') as f:
                        f.write(decoded)
                    t['decoded_file'] = fn
                    t['decoded_sha256'] = hashlib.sha256(decoded).hexdigest()
            texts.append(t)
    return {"ui_components": ui, "text_assets": texts}
