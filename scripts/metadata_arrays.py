import struct
from pathlib import Path
b=Path('work/apk/assets/bin/Data/Managed/Metadata/global-metadata.dat').read_bytes()
u=lambda off:struct.unpack_from('<I',b,off)[0]
strings=u(24);fields,fsz=u(96),u(100);defaults,dsz=u(64),u(68);data=u(72)
print('header',strings,fields,fsz,defaults,dsz,data)
fd={u(i):(u(i+4),u(i+8)) for i in range(defaults,defaults+dsz,12)}
arrays={}
for idx,off in enumerate(range(fields,fields+fsz,12)):
    start=strings+u(off);end=b.index(0,start);name=b[start:end].decode('utf8')
    if name.startswith('$$field-') and idx in fd:
        typ,doff=fd[idx];arrays[name]=b[data+doff:data+doff+64]
for a,c in [(2801,2802),(2814,2815)]:
    r=bytes(x^y for x,y in zip(arrays['$$field-'+str(a)],arrays['$$field-'+str(c)]))
    print(a,c,r, r.decode('utf8',errors='replace').split(chr(0xe44f))[0])
