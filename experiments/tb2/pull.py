"""pull.py NAME..: a task's image from Docker Hub, checked by its digests, unpacked under images/NAME/root. Everything belongs to the one user who unpacks it."""
import hashlib,json,os,shutil,sys,tarfile,urllib.request as u
from pathlib import Path
H=Path(__import__('os').environ['TB2']); A='application/vnd.oci.image.index.v1+json,application/vnd.docker.distribution.manifest.list.v2+json,application/vnd.oci.image.manifest.v1+json,application/vnd.docker.distribution.manifest.v2+json'
def one(n):
    d=H/'images'/n
    if (d/'config.json').exists(): return
    r='alexgshaw/'+n; t=json.load(u.urlopen(f'https://auth.docker.io/token?service=registry.docker.io&scope=repository:{r}:pull',timeout=30))['token']
    def get(k,x): return u.urlopen(u.Request(f'https://registry-1.docker.io/v2/{r}/{k}/{x}',headers={'Authorization':'Bearer '+t,'Accept':A}),timeout=60)
    def blob(x):
        b=get('blobs',x).read(); assert 'sha256:'+hashlib.sha256(b).hexdigest()==x,x; return b
    m=json.load(get('manifests','20251031'))
    if 'manifests' in m: m=json.load(get('manifests',next(x['digest'] for x in m['manifests'] if x['platform']['architecture']=='amd64')))
    R=d/'root'; R.mkdir(parents=True); import io
    for l in m['layers']:
        T=tarfile.open(fileobj=io.BytesIO(blob(l['digest'])),mode='r:*'); ms=T.getmembers()
        for x in ms:   # whiteouts of this layer first: they are about the layers below
            p=Path(x.name)
            if p.name=='.wh..wh..opq': [shutil.rmtree(c) if c.is_dir() and not c.is_symlink() else c.unlink() for c in ((R/p.parent).iterdir() if (R/p.parent).is_dir() else ())]
            elif p.name.startswith('.wh.'):
                c=R/p.parent/p.name[4:]; shutil.rmtree(c) if c.is_dir() and not c.is_symlink() else c.unlink(missing_ok=True)
        for x in ms:
            if Path(x.name).name.startswith('.wh.') or x.isdev(): continue
            c=R/x.name
            if c.is_symlink() or (c.exists() and not (c.is_dir() and x.isdir())): shutil.rmtree(c) if c.is_dir() and not c.is_symlink() else c.unlink()
            # links in an image point at the image's own root: refuse only what leaves the folder by its name
            if x.name.startswith('/') or '..' in Path(x.name).parts: continue
            x.uid,x.gid,x.uname,x.gname=os.getuid(),os.getgid(),'',''; x.mode|=0o700 if x.isdir() else 0o400; T.extract(x,R,filter='fully_trusted')
    (d/'config.json').write_bytes(blob(m['config']['digest'])); print(n,'ok',flush=True)
for n in sys.argv[1:]: one(n)
