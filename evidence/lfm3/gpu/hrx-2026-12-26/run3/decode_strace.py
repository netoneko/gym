import re,sys,collections
def table(path,prefix,base):
    t={}
    for m in re.finditer(r'#define\s+(%s\w+)\s+\w*IO\w*\(\s*(?:\w+\s*\+\s*)?(0x[0-9A-Fa-f]+|\d+)'%prefix,open(path).read()):
        t[int(m.group(2),0)+base]=m.group(1)
    return t
kfd=table('/usr/include/linux/kfd_ioctl.h','AMDKFD_IOC_',0)
amd={int(m.group(2),0):m.group(1) for m in re.finditer(r'#define\s+(DRM_AMDGPU_\w+)\s+(0x[0-9A-Fa-f]+)',open('/usr/include/drm/amdgpu_drm.h').read())}
drm={0x09:'DRM_IOCTL_GEM_CLOSE',0x2e:'DRM_IOCTL_PRIME_FD_TO_HANDLE',0x2d:'DRM_IOCTL_PRIME_HANDLE_TO_FD',0x00:'DRM_IOCTL_VERSION',0x0c:'DRM_IOCTL_GET_CAP',0x3c:'DRM_IOCTL_MODE?'}
c=collections.Counter(); first={}; t=collections.defaultdict(float)
for ln in open(sys.argv[1]):
    m=re.search(r'ioctl\(\d+<([^<>]+)(?:<[^>]*>)?>, (0x[0-9a-f]+)',ln)
    if not m: continue
    dev,req=m.group(1),int(m.group(2),16); nr=req&0xff
    if 'kfd' in dev: n=kfd.get(nr,'kfd nr 0x%x'%nr)
    elif 'dri' in dev: n=amd.get(nr-0x40,'amdgpu nr 0x%x'%nr) if nr>=0x40 else drm.get(nr,'drm nr 0x%x'%nr)
    else: n='0x%x'%req
    k=(dev.split('/')[-1],n); c[k]+=1; first.setdefault(k,ln.split()[1])
    d=re.search(r'<([0-9.]+)>\s*$',ln); t[k]+=float(d.group(1)) if d else 0
for k,v in sorted(c.items(),key=lambda x:first[x[0]]): print('%6d  %-10s %-34s %8.1f ms  first %s'%(v,k[0],k[1],t[k]*1e3,first[k]))
