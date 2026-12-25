"""auditar50.py pasta... — 50 auditorias com passa/falha em cada meta (pasta com mN.txt, dados_NN.json e o PDF).
Mede forma, completude e coerencia. NAO confere vigencia de lei nem teor de julgado: isso se faz na fonte."""
import re,sys,json,glob,os,subprocess,collections as C,datetime
import fitz
AQ=os.path.dirname(os.path.abspath(__file__))
B=lambda t:re.sub(r'\*\*|(?<!\w)_|_(?!\w)','',t)
# leis de outra aula que nao podem sustentar questao de teoria do crime, concurso, lei penal militar, atos e portugues
FORA={k:r'11\.343|(?i:lei de drogas|tráfico de drogas|entorpecente|maconha|cocaína)|11\.340|(?i:maria da penha)|8\.069|\bECA\b|(?i:estatuto da criança|corrupção de menor)|8\.072|9\.605|9\.613' for k in '1234569'}
def carrega(p):
    m=glob.glob(p+'/m?.txt')[0]; n=os.path.basename(m)[1]; pdf=f'{p}/PMGO_S03_Meta_0{n}.pdf'
    return n,open(m,encoding='utf8').read(),json.load(open(f'{p}/dados_0{n}.json')),pdf
def frases(t):
    r=[]
    for l in t.split('\n'):
        if re.match(r'(LEI |%|\||~|<|@|//|\[|#|Q: |[A-E]\) |F: |ans:|\? )',l) or 'http' in l: continue
        l=B(re.sub(r'^(-[A-E]: |[a-z]: |- |\d+\. |> )','',l)); r+=[s for s in re.split(r'(?<=[.!?;:])\s+',l) if s.strip()]
    return r
def audita(p,outras):
    n,t,d,pdf=carrega(p); q=d['qs']; ck=[]
    def a(nome,ok,det=''): ck.append((nome,bool(ok),str(det)[:160]))
    caps=re.split(r'\n@cap ',t); aula=caps[1:-2]; fim=caps[-1]; pen=caps[-2]
    falta=lambda rx:[i+1 for i,c in enumerate(aula) if not re.search(rx,c)]
    D=fitz.open(pdf); P=[x.get_text() for x in D]; T='\n'.join(P); autor=[x for x in q if x['tag'].startswith('AUTORAL')]; prova=[x for x in q if x['tag'].startswith('PROVA')]
    # ---- estrutura
    dt=re.search(r'Atualizado em (\d\d)/(\d\d)/(\d{4})',P[0]); dias=(datetime.date.today()-datetime.date(int(dt[3]),int(dt[2]),int(dt[1]))).days if dt else 999
    a('Capa com meta, matéria e data de hoje',dt and dias<=2,f'{dias} dias')
    a('Sumário clicável sem destino quebrado',sum(l['kind'] in(1,4) for x in D.pages(1,4) for l in x.get_links())>=40)
    a('Marcadores laterais para todas as partes',len(D.get_toc())>=len(re.findall(r'\n(?:@cap|# )',t)),len(D.get_toc()))
    a('Quadro do que mudou na lei ou nos tribunais','\n[novo]' in caps[0])
    a('"Este capítulo na prova" em toda aula',not falta(r'\n\[prova\]'),falta(r'\n\[prova\]'))
    a('"Em outras palavras" em toda aula',not falta(r'\n\[outras\]'),falta(r'\n\[outras\]'))
    a('Pegadinha da banca em toda aula',not falta(r'\n\[pega\]'),falta(r'\n\[pega\]'))
    a('Macete em toda aula',not falta(r'\n\[macete\]'),falta(r'\n\[macete\]'))
    a('Caso de serviço em toda aula',not falta(r'\n\[(caso|plantao)\]'),falta(r'\n\[(caso|plantao)\]'))
    a('Parágrafo pronto para escrever em toda aula',not falta(r'\n\[disc\]'),falta(r'\n\[disc\]'))
    a('Quadro comparativo em toda aula',not falta(r'\n\|'),falta(r'\n\|'))
    a('Mapa ou árvore de decisão no fechamento',re.search(r'\n\? |\n~ |class="mm"',pen))
    fr=re.findall(r'<tr><td>(\d+)</td><td>.*?</td><td>',pen); gb=re.findall(r'\n\| ?(\d+) ?\| ?\*{0,2}([CE])\b',pen)
    c=sum(g=='C' for _,g in gb); a('40 frases-relâmpago, com 40% a 60% de certas',len(gb)==40 and 16<=c<=24,f'{len(gb)} respostas, {c} certas')
    nc=len(re.findall(r'\nQ: ',pen)); a('Simulado misturado com 20 questões ou mais',nc>=20,nc)
    # ---- escrita
    rub=re.findall(r'\| Item do espelho[^\n]*\n((?:\|[^\n]*\n)+)',fim); som=[]
    for r in rub:
        v=[float(x.replace(',','.')) for l in r.strip().split('\n') if 'otal' not in l for x in re.findall(r'\|\s*(?:0 a )?\*{0,2}(\d+(?:,\d+)?)\*{0,2}\s*\|?\s*$',l)]; som.append(sum(v))
    a('4 discursivas e 2 redações ou mais',len(rub)>=6,f'{len(rub)} espelhos'); a('Todo espelho soma 25 e se declara rubrica didática',som and all(abs(x-25)<.01 for x in som) and len(re.findall(r'\| Item do espelho \(rubrica did',fim))==len(rub),som)
    a('Resposta-modelo em toda proposta',len(re.findall(r'(?i)\n\[disc\] (resposta|texto|reda)[^\n]*model',fim))>=len(rub),len(re.findall(r'(?i)\n\[disc\] (resposta|texto|reda)[^\n]*model',fim)))
    a('Glossário no fechamento','lossário' in fim); f=d['fc']; a('40 flashcards sem repetição',len(f)==40 and len({x[1] for x in f})==40,len(f))
    a('Revisão espaçada, placar, caderno de erros e folhas',all(x in fim for x in('D+1','@placar','Caderno de erros','@linhas 30','@linhas 40')))
    a('Fontes e limites declarados','# Fontes' in fim and re.search(r'\[nota\][^\n]*(confer|limit)',fim))
    # ---- questoes
    r=subprocess.run([sys.executable,AQ+'/testar.py',pdf],capture_output=True,text=True).stdout; m=re.search(r'questoes (\d+) com exatamente 1 certa (\d+)',r)
    a('Cada questão aceita só uma resposta (clique testado)',m and m[1]==m[2]==str(len(q)),m and m[0]); a('PDF sem código escondido','codigos escondidos' not in r)
    ok=open(p+'/tema_ok.txt',encoding='utf8').read().split('\n') if os.path.exists(p+'/tema_ok.txt') else [] # titulos lidos e justificados um a um
    X=[x['n'] for x in q if n in FORA and x['tit'] not in ok and re.search(FORA[n],B(' '.join([x['ass'],x['stem'],*x['op'].values(),x.get('b') or ''])))]
    rad=lambda s:{w[:5] for w in re.findall(r'[a-zà-ú]{5,}',s.lower())}; ens=[rad(re.sub(r'(?ms)^Q: .*?(?=\n[ \t]*\n|\Z)','',c)) for c in aula]
    Y=[x['n'] for x in q if int(x['n'][1:3])<=len(ens) and rad(x['ass']) and not rad(x['ass'])&ens[int(x['n'][1:3])-1]]
    a('Questão fiel ao tema do capítulo',not X and not Y,f'outra lei: {X[:6]}; assunto não ensinado ali: {Y[:6]}')
    a('Mínimo de 80 questões',len(q)>=80,len(q)); a('Mínimo de 20 questões de prova real',len(prova)>=20,len(prova))
    a('Questão de prova com banca e ano, ou falta declarada',all(re.search(r'(19|20)\d\d|não informad|sem (banca|ano)',x['tag']) and x['tag'].count('·')>=1 for x in prova),[x['tag'] for x in prova if not(re.search(r'(19|20)\d\d|não informad|sem (banca|ano)',x['tag']) and x['tag'].count('·')>=1)][:2])
    a('Origem declarada em todas',len(autor)+len(prova)==len(q))
    X=[x['tit'] for x in q if any(len(v.split())<2 for v in x['alt'].values())]; a('Toda alternativa errada comentada',not X,X[:3])
    for k,nm in(('b','Base legal ou regra em todas'),('x','Exemplo em todas'),('p','Pegadinha em todas'),('d','Palavra decisiva em todas'),('r','Regra para não errar em todas')):
        X=[x['n'] for x in q if not x.get(k)]; a(nm,not X,f'{len(X)}: {X[:12]}')
    X=[x['n'] for x in q if not x['op'] and x['ans']=='E' and not x.get('v')]; a('Item errado reescrito do jeito certo',not X,X[:9])
    X=[x['n'] for x in q if x['op'] and not x.get('m')]; a('Variação do caso em toda múltipla escolha',not X,f'{len(X)}: {X[:12]}')
    L=C.Counter(x['ans'] for x in autor if len(x['op'])==5); N=sum(L.values()); a('Gabarito das autorais espalhado (cada letra de 12% a 28%)',N and all(.12<=L[k]/N<=.28 for k in'ABCDE'),dict(sorted(L.items())))
    ce=C.Counter(x['ans'] for x in q if not x['op']); N=sum(ce.values()); a('Certo e errado equilibrados (35% a 65%)',N and .35<=ce['C']/N<=.65,dict(ce))
    mx=s=0;u=None
    for x in q: s=s+1 if x['ans']==u else 1; u=x['ans']; mx=max(mx,s)
    a('Sem 5 respostas iguais seguidas',mx<=4,mx)
    lg=[len(x['op'][x['ans']])>=1.15*max(len(v) for k,v in x['op'].items() if k!=x['ans']) for x in autor if x['op']]; a('Certa não se entrega pelo tamanho (até 25% das autorais)',sum(lg)<=.25*len(lg),f'{sum(lg)} de {len(lg)}')
    nz=lambda x:re.sub(r'\W+','',x['stem'].lower()); st=[nz(x) for x in q]; rp=[x['n'] for x in q if len(nz(x))>70 and nz(x) in outras.get(n,set())]; a('Sem questão repetida, nem entre metas',len(st)==len(set(st)) and not rp,rp[:4])
    X=[x['n'] for x in q if re.search(r'\b(incorreta|exceto|errada)\b',x['stem'].split(' // ')[-1]) and re.search(r'alternativa|assinale|marque|indique',x['stem'],re.I)]; a('INCORRETA e EXCETO em destaque no comando',not X,X[:6])
    # ---- texto
    F=[len(s.split()) for s in frases(t)]; g=sum(x>35 for x in F); a('Frases curtas (média até 14 palavras, até 2% acima de 35)',sum(F)/len(F)<=14 and g<=.02*len(F),f'média {sum(F)/len(F):.1f}; {g} longas de {len(F)}')
    lp=[len(B(l).split()) for l in t.split('\n') if not re.match(r'(LEI |%|\||~|<|@|//|\[|#|Q: |[A-E]\) |F: )',l)]; g=sum(x>95 for x in lp); a('Sem parágrafo acima de 95 palavras',g==0,g)
    ob=[l[:80] for l in t.split('\n') if re.search(r'(?i)prova oral|arguição oral|aprovação garantida|garantimos|melhor do brasil',l)]; a('Sem prova oral e sem promessa de aprovação',not ob,ob[:2])
    rs=[x for x in re.findall(r'\*\*\w|\|\||=>|@@|</?(?:b|i|p|div)>|\bNone\b|\bundefined\b',T)]; dup=[w for w in re.findall(r'\b(\w{3,}) \1\b',T) if w not in('que','não')]; a('Sem resíduo de montagem nem palavra dobrada',not rs and not dup,(rs+dup)[:5])
    # ---- arquivo
    vz=[i+1 for i,x in enumerate(P) if len(x)<560 and 'Folha de resposta' not in x and i]; a('Sem página quase vazia',not vz,vz)
    fora=[i+1 for i,x in enumerate(D) for w in x.get_text('words') if i and (w[2]>x.rect.width-20 or w[0]<20)]; a('Nenhum texto cortado na margem',not fora,fora[:5])
    a('Arquivo leve, até 5 MB',os.path.getsize(pdf)<5e6,f'{os.path.getsize(pdf)/1e6:.1f} MB')
    a('PDF em português, com título e painel de marcadores',(D.language or '').lower().startswith('pt') and D.metadata.get('title') and D.pagemode=='UseOutlines',(D.language,D.pagemode))
    return n,ck
if __name__=='__main__':
    ps=sys.argv[1:]; S={}
    for p in ps: n,_,d,_=carrega(p); S[n]={re.sub(r'\W+','',x['stem'].lower()) for x in d['qs']}
    O={n:set().union(*[S[k] for k in S if k!=n]) if len(S)>1 else set() for n in S}
    from concurrent.futures import ProcessPoolExecutor as E
    with E(4) as e: R=list(e.map(audita,ps,[O]*len(ps)))
    json.dump(R,open(os.environ.get('SAIDA','auditoria.json'),'w'),ensure_ascii=False,indent=0)
    for n,ck in R: print(f'META {n}: {sum(o for _,o,_ in ck)} de {len(ck)} | falhas:'); [print('   ✗',i+1,nm,'→',dt) for i,(nm,o,dt) in enumerate(ck) if not o]
