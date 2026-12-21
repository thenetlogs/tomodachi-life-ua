import struct,sys,os,json
def parse(d):
    assert d[:8]==b'MsgStdBn'
    bom=d[8:10]; e='<' if bom==b'\xff\xfe' else '>'
    nsec=struct.unpack_from(e+'H',d,0xe)[0]; p=0x20; labels={}; texts=[]
    for _ in range(nsec):
        mg=d[p:p+4]; sz=struct.unpack_from(e+'I',d,p+4)[0]; b=p+16
        if mg==b'LBL1':
            n=struct.unpack_from(e+'I',d,b)[0]
            for i in range(n):
                c,o=struct.unpack_from(e+'II',d,b+4+i*8); q=b+o
                for _ in range(c):
                    l=d[q]; nm=d[q+1:q+1+l].decode(); idx=struct.unpack_from(e+'I',d,q+1+l)[0]; labels[idx]=nm; q+=1+l+4
        elif mg==b'TXT2':
            n=struct.unpack_from(e+'I',d,b)[0]; offs=[struct.unpack_from(e+'I',d,b+4+4*i)[0] for i in range(n)]+[sz]
            for i in range(n):
                raw=d[b+offs[i]:b+offs[i+1]]; s=[]; j=0
                while j+1<len(raw):
                    c=struct.unpack_from(e+'H',raw,j)[0]; j+=2
                    if c==0: break
                    if c==0xE:
                        g,t,ps=struct.unpack_from(e+'HHH',raw,j); j+=6; s.append('{%d.%d:%s}'%(g,t,raw[j:j+ps].hex())); j+=ps
                    elif c==0xF:
                        g,t=struct.unpack_from(e+'HH',raw,j); j+=4; s.append('{/%d.%d}'%(g,t))
                    else: s.append(chr(c))
                texts.append(''.join(s))
        p=b+sz; p=(p+15)&~15
    return [(labels.get(i,str(i)),t) for i,t in enumerate(texts)]
if __name__=='__main__':
    for f in sys.argv[1:]:
        for l,t in parse(open(f,'rb').read()): print(l,'\t',t.replace('\n','/'))
