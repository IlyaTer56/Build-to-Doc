"""Bounded ARM64 disassembly. Only direct call targets are annotated."""
import argparse
import bisect
import json
import struct
from pathlib import Path


def disassemble(build_dir, rva, limit=600):
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
    if not 1 <= limit <= 5000:
        raise ValueError('limit must be 1..5000')
    root = Path(build_dir)
    script = json.loads((root / 'dump/script.json').read_text(encoding='utf8'))
    methods = {m['Address']: m['Name'] for m in script['ScriptMethod']}
    if rva not in methods:
        raise ValueError('RVA must be a known method start')
    addresses = sorted(methods)
    pos = bisect.bisect_right(addresses, rva)
    end = addresses[pos] if pos < len(addresses) else rva + limit * 4
    data = (root / 'libil2cpp.so').read_bytes()
    if data[:5] != b'\x7fELF\x02':
        raise ValueError('ELF64 required')
    phoff = struct.unpack_from('<Q', data, 32)[0]
    size, count = struct.unpack_from('<HH', data, 54)
    raw = None
    for i in range(count):
        typ, flags, offset, va, _, length, _, _ = struct.unpack_from('<IIQQQQQQ', data, phoff+i*size)
        if typ == 1 and flags & 1 and va <= rva < va+length:
            n = min(end-rva, limit*4, va+length-rva)
            raw = data[offset+rva-va:offset+rva-va+n]
            break
    if raw is None:
        raise ValueError('RVA not in executable segment')
    lines = [f'{methods[rva]} RVA={rva:#x}',
             'Boundary: next known method. Indirect calls require separate verification.']
    for ins in Cs(CS_ARCH_ARM64, CS_MODE_ARM).disasm(raw, rva):
        note = ''
        if ins.mnemonic in ('bl', 'b'):
            try:
                note = methods.get(int(ins.op_str.lstrip('#'), 16), '')
            except ValueError:
                pass
        lines.append(f'{ins.address:08x}  {ins.mnemonic:8} {ins.op_str:42} {note}'.rstrip())
    if end-rva > limit*4:
        lines.append('TRUNCATED: increase limit')
    return '\n'.join(lines)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('rva', type=lambda s: int(s, 0))
    p.add_argument('--limit', type=int, default=600)
    a = p.parse_args()
    print(disassemble(a.build, a.rva, a.limit))
