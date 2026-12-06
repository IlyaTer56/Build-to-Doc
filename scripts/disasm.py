import json,sys,struct,bisect
from pathlib import Path
from capstone import Cs,CS_ARCH_ARM64,CS_MODE_ARM
j=json.loads(Path('tools/Il2CppDumper/script.json').read_text(encoding='utf8'))
methods={m['Address']:m['Name'] for m in j['ScriptMethod']}
slots={s['Address']:s.get('Value',s.get('Name')) for k in ['ScriptString','ScriptMetadata','ScriptMetadataMethod'] for s in j[k]}
b=Path('work/apk/lib/arm64-v8a/libil2cpp.so').read_bytes()
phoff=struct.unpack_from('<Q',b,32)[0]; psz,pnum=struct.unpack_from('<HH',b,54)
segs=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*psz) for i in range(pnum)]
def raw(a,n):
    for t,fl,off,va,pa,sz,ms,al in segs:
        if t==1 and va<=a<va+sz:return b[off+a-va:off+a-va+n]
    return b''
from fr.xrefs import _relative_relocs
ro,ra=_relative_relocs('work/apk/lib/arm64-v8a/libil2cpp.so'); rel=dict(zip(map(int,ro),map(int,ra)))
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
for arg in sys.argv[1:]:
    addrs=[int(arg,16)] if arg.startswith('0x') else [a for a,n in methods.items() if arg in n]
    for a in addrs:
        ends=sorted(x for x in methods if x>a); end=ends[0] if ends else a+256
        print('\nMETHOD',hex(a),methods.get(a),hex(end))
        regs={}
        for ins in md.disasm(raw(a,min(end-a,12000)),a):
            op=ins.op_str; note=''
            parts=op.replace('[','').replace(']','').split(', ')
            if ins.mnemonic=='adrp':regs[parts[0]]=int(parts[1].lstrip('#'),16)
            elif ins.mnemonic in ('ldr','add') and len(parts)>1 and parts[1] in regs:
                base=regs[parts[1]]
                try: off=int(parts[2].lstrip('#'),0) if len(parts)>2 else 0
                except: off=0
                addr=base+off
                if ins.mnemonic=='ldr':
                    value=rel.get(addr)
                    if value is None:
                        r=raw(addr,8);value=int.from_bytes(r,'little') if r else 0
                    regs[parts[0]]=value
                    note=str(slots.get(addr,slots.get(value,'')))
                else:regs[parts[0]]=addr;note=str(slots.get(addr,''))
            elif ins.mnemonic in ('bl','b'):
                try: note=methods.get(int(op.lstrip('#'),16),'')
                except:pass
            print(f'{ins.address:08x}  {ins.mnemonic:8} {op:42} {note}')
