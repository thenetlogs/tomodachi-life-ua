import sys
def dec(d):
    t=d[0]; n=int.from_bytes(d[1:4],'little'); p=4
    if n==0: n=int.from_bytes(d[4:8],'little'); p=8
    out=bytearray()
    while len(out)<n:
        fl=d[p]; p+=1
        for i in range(8):
            if len(out)>=n: break
            if fl&(0x80>>i):
                if t==0x10:
                    b=d[p]<<8|d[p+1]; p+=2; ln=(b>>12)+3; ds=(b&0xfff)+1
                else:
                    ind=d[p]>>4
                    if ind==0:
                        ln=((d[p]&0xf)<<4|d[p+1]>>4)+0x11; ds=((d[p+1]&0xf)<<8|d[p+2])+1; p+=3
                    elif ind==1:
                        ln=((d[p]&0xf)<<12|d[p+1]<<4|d[p+2]>>4)+0x111; ds=((d[p+2]&0xf)<<8|d[p+3])+1; p+=4
                    else:
                        ln=ind+1; ds=((d[p]&0xf)<<8|d[p+1])+1; p+=2
                for _ in range(ln): out.append(out[-ds])
            else:
                out.append(d[p]); p+=1
    return bytes(out)
if __name__=='__main__':
    import os
    src,dst=sys.argv[1],sys.argv[2]
    for root,_,fs in os.walk(src):
        for f in fs:
            fp=os.path.join(root,f); d=open(fp,'rb').read()
            rel=os.path.relpath(fp,src); o=os.path.join(dst,rel); os.makedirs(os.path.dirname(o),exist_ok=True)
            if d[0] in (0x10,0x11) and 'LZ' in f:
                try: open(o,'wb').write(dec(d)); print('ok',rel,d[0],len(d))
                except Exception as e: print('FAIL',rel,e)
            else: print('raw',rel,d[:4].hex())
