"""treino.py saida.html dados_06.json [...] — treino interativo offline a partir das mesmas questoes e cartoes do PDF."""
import json,os,sys,re,html
out,*fs=sys.argv[1:]; QS=[];FC=[]
def f(t): # texto confiavel do proprio material: escapa e aplica so negrito/italico
    t=html.escape(str(t),False); t=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'\1',t)
    t=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',t); return re.sub(r'(?<!\w)_([^_]+)_(?!\w)',r'<i>\1</i>',t)
for a in fs:
    d=json.load(open(a))
    for q in d['qs']:
        t=q['tag']; b='PROVA' if t.startswith('PROVA') else next((x for x in ('AOCP','Cebraspe','FGV') if x in t),'Outras')
        QS.append(dict(id=d['meta']+'-'+q['n'],m=d['meta'],mt=d['titulo'],b=b,tag=t,t=f(q['tit']),s=[f(x) for x in q['stem'].split(' // ')],o={k:f(v) for k,v in q['op'].items()} or {'C':'Certo','E':'Errado'},ce=not q['op'],g=q['ans'],f=[f(x) for x in q['f']],a={k:f(v) for k,v in q['alt'].items()},c={k:f(q[k]) for k in 'xvpdrm' if q.get(k)},base=f(q.get('b') or '')))
    for i,(c,p,v) in enumerate(d['fc']): FC.append(dict(id=f"{d['meta']}-f{i}",m=d['meta'],mt=d['titulo'],c=c,p=f(p),v=f(v)))
T=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'treino_modelo.html'),encoding='utf8').read()
open(out,'w',encoding='utf8').write(T.replace('/*DADOS*/','const QS='+json.dumps(QS,ensure_ascii=False).replace('</','<\\/')+';const FC='+json.dumps(FC,ensure_ascii=False).replace('</','<\\/')+';'))
print(out,len(QS),'questoes',len(FC),'cartoes')
