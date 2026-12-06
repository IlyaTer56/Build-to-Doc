import concurrent.futures, json, pathlib, urllib.request
from pip._vendor.packaging.tags import sys_tags
from pip._vendor.packaging.utils import parse_wheel_filename
supported = list(sys_tags())
pkgs = {'UnityPy':'1.23.0','pyaxmlparser':None,'cryptography':None,'lz4':None,'brotli':None,'texture2ddecoder':None,'etcpak':None,'astc-encoder-py':None,'pyfmodex':None,'fsspec':None,'attrs':None,'lxml':None,'click':None,'colorama':None,'asn1crypto':None}
def download(pair):
    name,ver=pair
    url='https://pypi.org/pypi/'+name+('/'+ver if ver else '')+'/json'
    j=json.load(urllib.request.urlopen(url,timeout=30))
    matches=[]
    for f in j['urls']:
        if not f['filename'].endswith('.whl'): continue
        tags=parse_wheel_filename(f['filename'])[3]
        ranks=[supported.index(t) for t in tags if t in supported]
        if ranks: matches.append((min(ranks),f))
    if not matches: raise RuntimeError(name+' no wheel')
    f=min(matches,key=lambda x:x[0])[1]
    p=pathlib.Path('tools/wheels')/f['filename']
    if not p.exists(): urllib.request.urlretrieve(f['url'],p)
    print(name,p.name,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    list(ex.map(download,pkgs.items()))
