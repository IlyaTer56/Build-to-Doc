import base64,hashlib,struct,json,bz2,gzip,zlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
from cryptography.hazmat.primitives.padding import PKCS7
def rc4(data,key=b'wYWgbpF8NopZ8s2f'):
    s=list(range(256));j=0
    for i in range(256):
        j=(j+s[i]+key[i%len(key)])&255;s[i],s[j]=s[j],s[i]
    i=j=0;out=bytearray()
    for b in data:
        i=(i+1)&255;j=(j+s[i])&255;s[i],s[j]=s[j],s[i];out.append(b^s[(s[i]+s[j])&255])
    return bytes(out)
for n in ['perks','user_perks','list','ComputerSettings','usersDefaultWarrior','premium_packs']:
    p=Path('work/text_assets')/n
    if not p.exists():continue
    b=p.read_bytes();print(n,b[:40])
    try:
        raw=base64.b64decode(b,validate=True);d=rc4(raw);print('RC4:',repr(d[:160]))
        if d.startswith((b'<',b'<?',b'{')):
            Path('work/decoded').mkdir(exist_ok=True);(Path('work/decoded')/n).write_bytes(d)
    except Exception as e: print(type(e).__name__,e)
