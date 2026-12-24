"""limpar_codigos.py entrada.pdf saida.pdf — tira codigos @@...@@, cria marcadores, corrige paginas do sumario e prova que o texto nao mudou."""
import pymupdf as f,re,sys
src,out=sys.argv[1:]; d=f.open(src); full=[p.get_text() for p in d]; pos={}; n=0
for i,t in enumerate(full):
    for k in re.findall(r'@@MK:(\w+?)@@',t): pos.setdefault(k,i+1)
tit={}
for t in full[:4]:
    for m in re.finditer(r'CAPÍTULO (\d+) · (.+?)\n(?:\s*\.*\s*\n)?(\d+)\n',t): tit.setdefault(int(m[1]),(m[2].strip(),int(m[3])))
def titcap(c):
    if c in tit: return tit[c][0]
    ls=[]
    for b in d[pos[f'cap{c}']-1].get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                if s['size']>=18 and '@@' not in s['text']: ls.append(s['text'].strip())
    return ' '.join(ls)[:100].capitalize()
toc=[[1,'Sumário',2]]
for k,nm in (('sec1','Direitos autorais e uso deste material'),('sec2','Como usar este volume')):
    if k in pos: toc.append([1,nm,pos[k]])
for c in sorted(int(k[3:]) for k in pos if k[:3]=='cap'):
    toc.append([1,f'Capítulo {c} · {titcap(c)}',pos[f'cap{c}']])
    for pre,nm in (('q','Questões'),('g','Gabarito comentado')):
        q=[k for k in pos if re.match(rf'{pre}C0*{c}_',k)]
        if q:
            q.sort(key=lambda k:int(k.split('_')[1])); toc.append([2,f'{nm} ({len(q)})',pos[q[0]]])
            toc+=[[3,f"Questão {int(k.split('_')[1])}",pos[k]] for k in q]
fix=0
for pg in range(4):
    p=d[pg]; W=p.get_text('words'); todo=[]
    for c,(nm,num) in tit.items():
        if num==pos[f'cap{c}']: continue
        r=p.search_for(f'CAPÍTULO {c} ·')
        if not r: continue
        cand=[w for w in W if w[4]==str(num) and abs((w[1]+w[3])/2-(r[0].y0+r[0].y1)/2)<9 and w[0]>r[0].x1]
        for w in cand[-1:]: todo.append((f.Rect(w[:4]),pos[f'cap{c}']))
    st={}
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']: st[tuple(round(x) for x in s['bbox'][:2])]=s
    for r,num in todo: p.add_redact_annot(r+(.5,1.5,-.5,-1.5),fill=False,cross_out=False)
    if todo: p.apply_redactions(images=0,graphics=0,text=0)
    for r,num in todo:
        s=min((s for b in [st] for s in b.values()),key=lambda s:abs(s['bbox'][2]-r.x1)+abs(s['bbox'][1]-r.y0))
        fs=s['size']; c=s['color']; col=((c>>16)/255,(c>>8&255)/255,(c&255)/255); fn='hebo' if 'Bold' in s['font'] else 'helv'; w=f.get_text_length(str(num),fn,fs*.92)
        p.insert_text((r.x1-w,s['origin'][1]),str(num),fontname=fn,fontsize=fs*.92,color=col); fix+=1
for i,p in enumerate(d):
    if '@@' not in full[i]: continue
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                if '@@' in s['text']: p.add_redact_annot(f.Rect(s['bbox'])+(-.3,-.2,.3,.2),fill=False,cross_out=False); n+=1
    p.apply_redactions(images=0,graphics=0,text=0)
toc=[[a,re.sub(r'[\x80\xa0€\s]+',' ',b),c] for a,b,c in toc]; d.set_toc(toc,collapse=1); d.set_pagemode('UseOutlines'); d.save(out,garbage=3,deflate=True,use_objstms=1)
# prova: texto identico, salvo codigos e numeros corrigidos
e=f.open(out); dif=[]; cod=0; N=lambda t:sorted(re.sub(r'@@[^@\n]*@@','',t).split())
for i,p in enumerate(e):
    t=p.get_text(); cod+=t.count('@@'); 
    if N(t)!=N(full[i]): dif.append(i+1)
print(out,'pgs',len(e),'codigos',cod,'removidos',n,'marcadores',len(e.get_toc()),'nums corrigidos',fix,'paginas com texto diferente',dif[:20],len(dif))
print([x for x in e.get_toc() if x[0]==1][:6])
