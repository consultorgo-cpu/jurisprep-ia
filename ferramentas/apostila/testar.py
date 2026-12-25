"""testar.py apostila.pdf [base.txt] — confere botoes, tags cruas, paginas curtas e cobertura do material-base."""
import fitz,json,re,subprocess,sys,tempfile,unicodedata,os
d=fitz.open(sys.argv[1]); W=[]; t=''; ruim=0
for i,p in enumerate(d):
    x=p.get_text(); t+=' '+x
    if len(x)<650: print('pagina curta',i+1)
    if re.search(r'</?(b|i|br|p|div)>',x): print('ERRO tag crua na pagina',i+1); 
    for w in p.widgets() or []: W.append([w.field_name,w.script or ''])
cod=re.findall(r'@@[^@\n]{0,40}@@|\{\{[^}\n]{0,30}\}\}',t) # codigo de montagem esquecido: aparece na busca e na copia, e pode entregar o gabarito
if cod: ruim=1; print('ERRO',len(cod),'codigos escondidos, ex.:',cod[:3])
if not d.get_toc(): ruim=1; print('ERRO sem marcadores laterais')
j=os.path.join(tempfile.mkdtemp(),'w.json'); json.dump(W,open(j,'w'))
js='''const W=require(process.argv[1]);const F={};for(const[n]of W)F[n]={value:""};const N=Object.keys(F);
const ctx={numFields:N.length,getNthFieldName:i=>N[i],getField:n=>{if(!F[n])throw Error("campo "+n);return F[n]}};let ok={},tot={};
for(const[n,s]of W){if(!s||!/^b_C\\d\\d_/.test(n))continue;new Function(s).call(ctx);const k=n.replace(/^b_/,"").replace(/_[^_]+$/,"");tot[k]=1;if(F["r_"+k].value.includes("ACERTOU"))ok[k]=(ok[k]||0)+1}
const a=Object.keys(tot).length,b=Object.values(ok).filter(x=>x==1).length;console.log("questoes",a,"com exatamente 1 certa",b);process.exit(a==b?0:1)'''
r=subprocess.run(['node','-e',js,j],capture_output=True,text=True); print(r.stdout,r.stderr)
if len(sys.argv)>2:
    N=lambda s:re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode())
    T=N(t); f=[s for s in re.split(r'(?<=[.?!;:])\s+|\n',open(sys.argv[2],encoding='utf8').read()) if len(N(s))>45 and N(s)[:40] not in T]
    print(len(f),'frases da base reescritas ou ausentes: leia uma a uma'); print('\n'.join(f))
sys.exit(r.returncode or ruim)
