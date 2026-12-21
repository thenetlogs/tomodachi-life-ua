import sys,os,struct
def parse(d):
    hl=struct.unpack_from('<H',d,6)[0]; tab=struct.unpack_from('<I',d,0xc)[0]
    toff=struct.unpack_from('<I',d,0x10)[0]
    # entries 12 bytes each
    n=struct.unpack_from('<I',d,toff+8)[0]
    ents=[struct.unpack_from('<III',d,toff+i*12) for i in range(n)]
    noff=toff+n*12
    def name(o):
        s=bytearray(); p=noff+o
        while True:
            c=d[p:p+2]; p+=2
            if c==b'\0\0': break
            s+=c
        return s.decode('utf-16le')
    res=[]; stack=[(n,'')]; path=''
    dirs=[]
    for i,(a,b,c) in enumerate(ents):
        isdir=a>>24; nm=name(a&0xffffff)
        while dirs and i>=dirs[-1][0]: dirs.pop()
        p='/'.join([x[1] for x in dirs]+[nm])
        if isdir: dirs.append((c,nm))
        else: res.append((p,d[b:b+c]))
    return res
if __name__=='__main__':
    src,dst=sys.argv[1],sys.argv[2]
    for p,b in parse(open(src,'rb').read()):
        o=os.path.join(dst,p.strip('/').replace('..','_')); os.makedirs(os.path.dirname(o) or '.',exist_ok=True); open(o,'wb').write(b); print(len(b),p)
