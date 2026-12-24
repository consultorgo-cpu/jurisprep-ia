"""aliviar.py entrada.pdf saida.pdf — reduz o arquivo sem mexer no que se ve."""
import pymupdf as f,re,sys,zlib
from concurrent.futures import ProcessPoolExecutor as X
N=re.compile(rb'-?\d+\.\d{3,}')
def r(m):
    x=(b'%.2f'%float(m[0])).rstrip(b'0').rstrip(b'.'); return b'0' if x==b'-0' else x
def go(s): # so linhas de caminho (m l c re), nunca matriz, cor nem texto
    L=s.split(b'\n')
    return zlib.compress(b'\n'.join(N.sub(r,l) if l.endswith((b' c',b' l',b' m',b' re')) else l for l in L),9)
if __name__=='__main__':
    a,b=sys.argv[1:]; d=f.open(a); xs=[]
    for p in d: xs+=p.get_contents()
    xs=list(dict.fromkeys(xs)); a0=a1=0
    with X(4) as ex:
        for x,z in zip(xs,ex.map(go,[d.xref_stream(x) for x in xs],chunksize=40)):
            o=len(d.xref_stream_raw(x)); a0+=o; a1+=min(o,len(z))
            if len(z)<o: d.update_stream(x,z,compress=False); d.xref_set_key(x,'Filter','/FlateDecode')
    d.save(b,garbage=4,deflate=True,use_objstms=1); print(a,a0//1000,'->',a1//1000,'KB de conteudo')
