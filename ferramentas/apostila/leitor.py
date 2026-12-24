"""leitor.py saida.html leitor_01.json leitor_06.json ... [--treino treino.html] — junta todas as metas em UM so HTML, que funciona sem internet.
Cada leitor_NN.json e gravado por motor.py junto com o PDF da meta."""
import os,io,base64,html,json,sys
AQ=os.path.dirname(os.path.abspath(__file__))
def logo(D):
    from PIL import Image
    im=Image.open(D+'/logo.png').convert('RGB'); im.thumbnail((420,420)); b=io.BytesIO(); im.save(b,'WEBP',quality=82)
    return 'data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
def grava(D,M,capa,H,toc,fx):
    c=''.join(H)
    json.dump(dict(id=f"s{M['sem']}m{M['meta']}",sem=M['sem'],meta=M['meta'],mat=M['mat'],nome=M['titulo'],q=c.count('<div class="q"'),fc=c.count('id="ff'),nav=''.join(f'<a class="n{n}" href="#{a}">{fx(x,0)}</a>' for n,x,a in toc),capa=capa,corpo=c,logo=logo(D)),open(f"{D}/leitor_{M['meta']}.json",'w',encoding='utf8'),ensure_ascii=False)
def junta(out,js,treino=None):
    J=sorted((json.load(open(j,encoding='utf8')) for j in js),key=lambda x:x['meta']); assert len({x['id'] for x in J})==len(J),'meta repetida'
    t=open(AQ+'/leitor_modelo.html',encoding='utf8').read()
    tp=''.join(f'<template id="t-{x["id"]}">{x["capa"].replace("logo.png",x["logo"])}{x["corpo"]}</template><template id="n-{x["id"]}">{x["nav"]}</template>' for x in J)
    tr=base64.b64encode(open(treino,'rb').read()).decode() if treino else ''
    dados=json.dumps([{k:x[k] for k in ('id','sem','meta','mat','nome','q','fc')} for x in J],ensure_ascii=False).replace('</','<\\/')
    for k,v in dict(CSS=open(AQ+'/estilo.css',encoding='utf8').read().replace('@page{','@page x{'),SEM=html.escape(J[0]['sem']),LOGO=J[0]['logo'],METAS=dados,MODELOS=tp,TREINO=tr).items(): t=t.replace('{{'+k+'}}',v)
    assert '{{' not in t and '@@' not in t
    open(out,'w',encoding='utf8').write(t); print(out,len(J),'metas',sum(x['q'] for x in J),'questoes',round(os.path.getsize(out)/1e6,2),'MB')
if __name__=='__main__':
    a=sys.argv[1:]; tr=None
    if '--treino' in a: i=a.index('--treino'); tr=a[i+1]; del a[i:i+2]
    junta(a[0],a[1:],tr)
