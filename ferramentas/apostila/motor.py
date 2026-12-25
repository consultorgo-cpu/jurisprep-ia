"""motor.py conteudo.txt saida.pdf — texto marcado -> PDF no padrao dos volumes de Delegado, com questoes clicaveis.
Pasta de trabalho (variavel APOSTILA_DIR, padrao: pasta do conteudo): logo.png, a_CODIGO.txt com o texto oficial da lei, q2.json (opcional).
Requer: pip install pymupdf; playwright (node) com Chromium; fontes Poppins em ~/.fonts."""
import re,sys,json,html,subprocess,os,datetime
import fitz
src,out=sys.argv[1:3]; AQ=os.path.dirname(os.path.abspath(__file__)); D=os.path.abspath(os.environ.get('APOSTILA_DIR') or os.path.dirname(os.path.abspath(src)))
L=open(src,encoding='utf8').read().split('\n')
Q2=json.load(open(D+'/q2.json')) if os.path.exists(D+'/q2.json') else {}
M={}
while L and L[0].startswith('%'):
    k,v=L.pop(0)[1:].split('=',1); M[k.strip()]=v.strip()
# ---------- texto
REF=r'''(?:(?:CPPM|CPM|CPP|CP|CF/88|CF)[,]\s)?\b[Aa]rts?\.\s\d+[º°]?(?:-[A-Z])?(?:(?:,\s|\se\s|\sa\s)(?:§§?\s?\d+[º°]?(?:-[A-Z])?|[IVXL]+\b|parágrafo único|caput|alíneas?\s"[a-z]"|"[a-z]"|\d+[º°]?(?:-[A-Z])?(?!\s*(?:dias|horas|anos|meses|h\b))(?![\d/.])))*|§§?\s?\d+[º°]?|\bLei\s(?:nº\s)?[\d.]+/\d{4}|\bSúmula(?:\sVinculante)?\s\d+|\bSV\s\d+|\bTema\s\d+(?:\.\d{3})?|\b(?:ADI|ADPF|HC|RHC|RE)\s[\d.]+(?:/[A-Z]{2})?|\bEC\s\d+/\d{4}'''
RED=r'\b(?:[Nn]ão|NÃO|[Nn]unca|NUNCA|[Nn]enhuma?|[Ss]alvo|[Ee]xceto|[Ss]omente|[Aa]penas|[Ss]empre|[Jj]amais|[Vv]edad[oa]s?|[Pp]roibid[oa]s?|[Pp]roíbe|[Ee]rrad[oa]s?|ERRADO|[Ii]mprorrogáve(?:l|is))\b'
NUM=r'\b(?:\d+|vinte|trinta|quarenta|cinco|quinze|três|quatro|quarenta e oito|48 \(quarenta e oito\))\s(?:dias|horas|meses)(?:\sconsecutivas)?\b'
PAT=re.compile(f'({REF})|({RED})|({NUM})')
def hl(t,lei=False): # destaque completo so na lei literal; no texto corrido, apenas artigos e prazos, para nao cansar a leitura
    if not lei: return PAT.sub(lambda m:m[0] if m[2] else f'<b class="n">{m[0]}</b>' if m[3] else f'<b class="l">{m[0]}</b>',t)
    return PAT.sub(lambda m:f'<b class="r">{m[0]}</b>' if m[2] else f'<b class="n">{m[0]}</b>' if m[3] else f'<b class="l">{m[0]}</b>',t)
def fx(t,h=True,lei=False):
    t=html.escape(t,False)
    t=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<a href="\2">\1 ↗</a>',t)
    t=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',t); t=re.sub(r'(?<!\w)_([^_]+)_(?!\w)',r'<i>\1</i>',t)
    if h: t=''.join(p if p.startswith('<') else hl(p,lei) for p in re.split(r'(<a .*?</a>|<[^>]+>)',t))
    return t
# ---------- lei literal
ORT=dict(p.split('>') for p in 'têrmos>termos têrmo>termo pôsto>posto fôr>for fôrças>forças dêle>dele dêste>deste dêste>deste nêle>nele Êste>Este Êsse>Esse êste>este êle>ele aquêle>aquele Tôdas>Todas tôdas>todas fôlhas>folhas fôro>foro prêso>preso sôlto>solto sôbre>sobre acêrca>acerca colhêr>colher nôvo>novo fôssem>fossem estabelecimento>estabelecimento dactilografadas>datilografadas interêsse>interesse êrro>erro dêsse>desse nêste>neste acôrdo>acordo exercê-la>exercê-la têrço>terço fôrça>força tôda>toda comêço>começo segrêdo>segredo pôr>pôr'.split())
def lei(cod,arts):
    s=re.sub(r'\s+',' ',open(f'{D}/a_{cod}.txt',encoding='utf8').read()); h=''
    for n in arts.split():
        m=re.search(rf'\bArt\.?\s*{n}(?:[ºo°]|\.|(?=[\s-]))(?!-[A-Z]\b)(?=\.?\s*(?:[-–]\s*)?[A-ZÀÊÉ\[(])',s) if '-' not in n else re.search(rf'\bArt\.\s*{n}\.',s)
        assert m,(cod,n)
        r=s[m.start():]; e=re.search(r'(?<!nos )(?<!dos )(?<!do )(?<!no )(?<!\()\bArt\.?\s*\d+(?:-[A-Z])?\s*[ºo°.]?\s*[-–.]?\s*(?=[A-ZÊÉ(\[])',r[8:]); r=r[:8+e.start()] if e else r[:3000]
        r=re.split(r' (?:TÍTULO|CAPÍTULO|#+) ',r)[0]; r=re.sub(r'(?:\s*(?:>|\*\*[^*]+\*\*))+\s*$','',r) # citacao e rubrica do titulo seguinte
        r=re.sub(r'\[\((?:Vide|Vig|Pro).*?\)\]','',r); r=re.sub(r'\[(?:Promulgação partes vetadas|Visualizar dispositivos do STF|Vigência)\]','',r); r=re.sub(r'\s+Seção [IVX]+ [A-ZÀ-Ý ,]{4,}$','',r.rstrip())
        r=re.sub(r'\[\((Inclu|Reda|Renum)[^)]*?(Lei|Emenda Constitucional) nº ([\d.]+),? de ([^)]*?(\d{4}))\)\]',r'{\2 \3/\5}',r)
        r=re.sub(r'(§\s?\d+)\s*\*{0,2}\s*[º°]\*{0,2}\s*[-–]\s*',r'\1º ',r); r=re.sub(r'Parágrafo único\s*[-–]\s*','Parágrafo único. ',r); r=re.sub(r'\*\*caput\*\*','caput',r); r=re.sub(r'\s*\*\*[^*]+\*\*\s*',' ',r).replace('_','')
        r=re.sub(r'\[([^\]]*)\]',r'\1',r); r=re.sub(r'(?<= )3º (?=São ded)','§ 3º ',r); r=re.sub(r'^Art\.?\s*','Art. ',r); r=re.sub(r'^(Art\. \d+(?:[ºo°]|\.))(?=[A-ZÀ-Ý])',r'\1 ',r).replace('~~~~','')
        r=re.sub(r'(\{[^}]+\})(?:\s*\1)+',r'\1',r) # a rubrica removida deixava a mesma nota de redacao repetida
        for a,b in ORT.items(): r=re.sub(rf'\b{a}\b',b,r)
        r=re.sub(r'(§\s?\d+)o(?=\s)',r'\1º',r); r=re.sub(r'\b(Lei|Lei Complementar|Decreto-Lei|Decreto) no(?= \d)',r'\1 nº',r)
        r=re.sub(r'\s+(?=§\s?\d+[º°]\s(?=[A-ZÀ-Ý(])|§\s?\d\d\.\s|Parágrafo único\. |[a-i]\) |[IVX]+ [-–—] )','\n',r).strip()
        r=re.sub(r'(?:\s*>)+\s*$','',r); r=re.sub(r'\( (?=arts?\.)','(',r); r=re.sub(r'(§§ [^)]*? e \d+)o\b',r'\1º',r)
        ps=r.split('\n'); h+=f'<div class="art"><p>'+re.sub(r'^(Art\. [\dA-Z-]+[º°]?\.?)',r'<b class="an">\1</b>',hl(html.escape(ps[0],False)).replace('<b class="l">Art.','Art.') if 0 else fx(ps[0],0).replace('Art. '+n,f'<b class="an">Art. {n}</b>',1) )+'</p>'
        for p in ps[1:]:
            k='al' if re.match(r'[a-i]\)|[IVX]+ ',p) else 'pg'; h+=f'<p class="{k}">{fx(p,lei=True)}</p>'
        h+='</div>'
    return re.sub(r'\{([^}]+)\}',r'<span class="red">(\1)</span>',h)
# ---------- blocos
BX=dict(prova=('🧭','blue'),outras=('💬','green'),ex=('💡','green'),regra=('🎯','red'),quadro=('🧩','blue'),mapa=('🗺️','blue'),pega=('⚠️','purple'),macete=('🧠','yellow'),caso=('🚨','orange'),lei=('📜','law'),julg=('⚖️','navy'),oral=('🎙️','teal'),disc=('✍️','navy'),rev=('🧠','blue'),plantao=('👮','teal'),novo=('🆕','teal'),peca=('📄','paper'),nota=('📌','grey'),fc=('🃏','yellow'),fcr=('🔑','navy'))
H=[];toc=[];state=dict(box=None,cap=0,deg=0,qs=[],ul=None)
def shut():
    if state['ul']: H.append(f"</{state['ul']}>"); state['ul']=None
def close():
    shut()
    if state['box']: H.append('</div>'); state['box']=None
def tabela(rows):
    c=[[x.strip() for x in r.strip()[1:].split('|')] for r in rows]; n=max(map(len,c))
    return f'<table{" class=cu" if n and len(rows)<=9 else ""}><thead><tr>'+''.join(f'<th>{fx(x,0)}</th>' for x in c[0]+['']*(n-len(c[0])))+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{fx(x)}</td>' for x in r+['']*(n-len(r)))+'</tr>' for r in c[1:])+'</tbody></table>'
def flush_q():
    qs=state['qs']; state['qs']=[]
    if not qs: return
    c=state['cap']; close()
    H.append(f'<h2 id="q{c}">Questões do capítulo {c}</h2><div class="bx green"><div class="t"><i>💡</i>Como resolver</div><p>Resolva <b>sem consultar</b>. Toque na alternativa inteira: o PDF diz na hora se você acertou. Depois anote sua certeza: <b>C</b> (sabia), <b>D</b> (dúvida) ou <b>X</b> (chutei).</p><p>'+('As de prova vêm primeiro. ' if any(q['tag'].startswith('PROVA') for q in qs) else 'Aqui todas são autorais. ')+'Toda questão <b>autoral</b> está identificada.</p></div>'); toc.append((2,f'Questões do capítulo {c}',f'q{c}'))
    qs.sort(key=lambda q:not q['tag'].startswith('PROVA'))
    TQ.extend(qs)
    for i,q in enumerate(qs,1):
        q['n']=f'C{c:02d}-{i:02d}'; q['aula']=state['tit']; k=q['n'].replace('-','_'); ce=not q['op']
        ls=['C','E'] if ce else list(q['op'])
        H.append(f'''<div class="q" id="p{k}"><div class="qm"><b>{q['n']}</b> {html.escape(q['tag'])}</div><div class="qc">{html.escape(M['mat'])} › {html.escape(q['aula'])} › <b>{html.escape(q['ass'])}</b> · <span>{q['cat']}</span></div><p class="qt">{fx(q['tit'],0)}</p>'''+''.join(f'<p>{fx(x,0)}</p>' for x in q['stem'].split(' // '))+('<div class="ce">' if ce else '')+''.join(f'<a class="op" href="https://mk.x/{k}/{l}/{q["ans"]}"><b>{l}</b><span>{dict(C="Certo",E="Errado")[l] if ce else fx(q["op"][l],0)}</span></a>' for l in ls)+('</div>' if ce else '')+f'''<div class="rs"><a class="res" href="https://rs.x/{k}">&nbsp;</a><span class="ct2">Certeza: C · D · X</span><a class="v" href="#g{k}">Ver comentário ›</a></div></div>''')
    H.append(f'<h2 id="g{c}" class="nova">Gabarito e comentários do capítulo {c}</h2><div class="gr"><div class="t"><i>🔑</i>Gabarito rápido</div>'); toc.append((2,f'Gabarito e comentários do capítulo {c}',f'g{c}'))
    for q in qs:
        k=q['n'].replace('-','_'); w={'C':'CERTO','E':'ERRADO'}[q['ans']] if not q['op'] else q['ans']; q['w']=w
        H.append(f'''<a class="{'e' if w=='ERRADO' else ''}" href="#g{k}"><b>{q['n']}</b> {w}</a> ''')
    H.append('</div>')
    H.append(f'<div class="pl"><a href="https://pl.x/c{c:02d}">PLACAR DESTE CAPÍTULO</a><a class="res" href="https://rs.x/CAP{c:02d}">&nbsp;</a></div>')
    for q in qs:
        k=q['n'].replace('-','_'); w=q['w']; e=w=='ERRADO'; ce=not q['op']
        cu=' cu' if sum(map(len,q['f']+list(q['alt'].values())+[str(q.get(x) or '') for x in 'bxvpdrm']))<1100 else ''
        H.append(f'''<div class="g{' ge' if e else ''}{cu}" id="g{k}"><div class="qm"><b>{q['n']}</b> · Gabarito: <em>{w}</em> {html.escape(q['tag'])}</div><p class="s">{'Por que o item está '+w.lower() if ce else 'Por que a alternativa '+w+' está certa'}</p>'''+''.join(f'<p>{fx(x)}</p>' for x in q['f']))
        for key,rot in (('b','Base'),('x','Exemplo'),('v','Como o item ficaria certo')):
            if q.get(key): H.append(f'<p><b>{rot}:</b> {fx(q[key])}</p>')
        if q['alt']: H.append('<p class="s">Por que as outras estão erradas</p>'+''.join(f'<p class="ae"><b class="r">{l} — Errada.</b> {fx(t)}</p>' for l,t in q['alt'].items() if l!=q['ans']))
        for key,rot in (('p','O pega'),('d','A palavra decisiva'),('r','Como não errar mais'),('m','E se a banca mudar o caso?')):
            if q.get(key): H.append(f'<p><b class="s">{rot}{"" if rot[-1]=="?" else ":"}</b> {fx(q[key])}</p>')
        H.append(f'<div class="vq"><a href="#p{k}">‹ Voltar à questão</a></div></div>')
i=0;FC=[];TQ=[]
while i<len(L):
    s=L[i].rstrip(); i+=1
    if not s: shut(); continue
    if s.startswith('//'): continue
    m=re.match(r'\[(\w+)\]\s*(.*)',s)
    if s.startswith('@cap'):
        close(); flush_q(); t,sub=[x.strip() for x in s[4:].split('|')]; state['cap']+=1; c=state['cap']; state['tit']=t; toc.append((1,f'CAPÍTULO {c} · {t}',f'c{c}'))
        H.append(f'<div class="cap" id="c{c}"><div class="ct">CAPÍTULO {c}</div><h1>{t}</h1><p>{sub}</p></div>')
    elif s=='@fimq': close(); flush_q()
    elif s.startswith('# '):
        close(); a=f's{len(toc)}'; toc.append((2,s[2:],a)); H.append(f'<h2 id="{a}">{fx(s[2:],0)}</h2>')
    elif s.startswith('## '):
        close(); state['deg']+=1; H.append(f'<h3>◆ Degrau {state["deg"]} · {fx(s[3:],0)}</h3>')
    elif s.startswith('### '): shut(); H.append(f'<h4>{fx(s[4:],0)}</h4>')
    elif s=='[/]': close()
    elif s.startswith('LEI '): 
        shut(); _,cod,ar=s.split(' ',2); H.append(lei(cod,ar))
    elif m and m[1] in BX: 
        close(); ic,co=BX[m[1]]; H.append(f'<div class="bx {co}"><div class="t"><i>{ic}</i><span>{fx(m[2],0)}</span></div>'); state['box']=1
    elif s.startswith('|'):
        shut(); r=[s]
        while i<len(L) and L[i].startswith('|'): r.append(L[i]); i+=1
        H.append(tabela(r))
    elif s.startswith('~ '): shut(); H.append('<div class="fl">'+'<u>➜</u>'.join(f'<span>{fx(x.strip(),0)}</span>' for x in s[2:].split(';'))+'</div>')
    elif s.startswith('? '):
        shut(); p,y,n=[x.strip() for x in s[2:].split('=>')]; H.append(f'<div class="dt"><div class="dp">{fx(p,0)}</div><div class="dy"><b>SIM</b> {fx(y)}</div><div class="dn"><b>NÃO</b> {fx(n)}</div></div>')
    elif s.startswith('F: '): FC.append([x.strip() for x in s[3:].split('|')])
    elif s=='@frentes':
        H.append('<div class="fcs">'+''.join(f'<div id="ff{k}"><small>{c} · {k:02d}</small><p>{fx(f,0)}</p><a href="#fv{k}">Ver resposta ›</a></div>' for k,(c,f,v) in enumerate(FC,1))+'</div>')
    elif s=='@versos': H.append('<table class="vs"><thead><tr><th>Cartão</th><th>Resposta</th></tr></thead><tbody>'+''.join(f'<tr id="fv{k}"><td><a href="#ff{k}">{k:02d} ‹</a></td><td>{fx(v)}</td></tr>' for k,(c,f,v) in enumerate(FC,1))+'</tbody></table>')
    elif s.startswith('@linhas'): H.append(f'<div class="fo d{s.split()[1]}">'+''.join(f'<div>{k:02d}</div>' for k in range(1,int(s.split()[1])+1))+'</div>')
    elif s=='@placar': H.append('<div class="pl"><a href="https://pl.x/calc">CALCULAR MEU PLACAR</a><a class="res" href="https://rs.x/PLACAR">&nbsp;</a><a class="lp" href="https://pl.x/limpa">LIMPAR RESPOSTAS</a></div>')
    elif s=='@pag': close(); H.append('<div class="pb"></div>')
    elif s.startswith('<'): shut(); H.append(s)
    elif s.startswith('QX '):
        a=[x.strip() for x in s[3:].split('||')]; q=Q2[a[0]]; c=q['com']; ban=q['cab'].split(' · ')[0].replace('Instituto ','')
        cl=lambda t:re.sub(r'^(Correta|Incorreta|Certa|Errada)\s*[:.]\s*','',re.sub(r'<b>|</b>','**',t)).strip()
        up=lambda t:t[:1].upper()+t[1:]
        state['qs'].append(dict(tag=f'AUTORAL · estilo {ban} · {a[0]}',ass=a[1],cat=a[2],tit=a[3],stem=q['stem'],op=q['op'],ans=c['gab'],f=[c['tese'],up(cl(c[c['gab']]))],b=c['fund'],alt={l:up(cl(c[l])) for l in q['op'] if l!=c['gab']},p=c['raio'],r=c['regra'],m=c['caso'],x=a[4] if len(a)>4 else None))
    elif s.startswith('Q: '):
        a=[x.strip() for x in s[3:].split('||')]; q=dict(tag=a[0],ass=a[1],cat=a[2],tit=a[3],stem=a[4],op={},alt={},f=[])
        while i<len(L) and L[i].strip():
            y=L[i].strip(); i+=1; mm=re.match(r'([A-E])\) (.*)',y); aa=re.match(r'-([A-E]): (.*)',y)
            if mm: q['op'][mm[1]]=mm[2]
            elif aa: q['alt'][aa[1]]=aa[2]
            else:
                k,v=y.split(': ',1); assert k in ('ans','f','b','x','v','p','d','r','m'),y
                q['f'].append(v) if k=='f' else q.__setitem__(k,v)
        assert q['ans'] and q['f'],a; assert not q['op'] or set(q['alt'])|{q['ans']}==set(q['op']),(a[3],q['alt'].keys())
        state['qs'].append(q)
    elif re.match(r'(- |\d+\. )',s):
        k='ul' if s[0]=='-' else 'ol'
        if state['ul']!=k: shut(); H.append(f'<{k}>'); state['ul']=k
        H.append('<li>'+fx(re.sub(r'^(- |\d+\. )','',s))+'</li>')
    else: shut(); H.append(f'<p>{fx(s)}</p>')
close(); flush_q()
CSS=open(AQ+'/estilo.css').read()
itens=''.join(f'<li>{fx(x.strip(),0)}</li>' for x in M['itens'].split(';'))
CAPA=f'''<section class="capa"><div class="cm"><div class="k1">MENTORIA MENTES SUPERIORES</div><div class="k2"><b>PMGO</b> SOLDADO E CADETE (CFO) · OBJETIVA, DISCURSIVA E REDAÇÃO</div><hr><div class="k3">POLÍCIA MILITAR DE GOIÁS · SEMANA {M['sem']}</div><div class="k4">META {M['meta']} — {M['mat'].upper()}</div><h1>{M['titulo'].upper()}</h1><p>{M['sub']}</p><ul>{itens}</ul><img src="logo.png"><div class="k5"><span>Material autoral · Professor Vanildo</span><span>Atualizado em {datetime.date.today():%d/%m/%Y}</span></div></div></section>'''
def doc(pg):
    n=iter(range(9999)); corpo=re.sub('☐',lambda _:f'<a class="ck" href="https://ck.x/{next(n)}">☐</a>',''.join(H)) # quadradinhos viram caixas de marcar
    t='<h2 class="sum">Sumário</h2><div class="toc">'+''.join(f'<a class="n{n}" href="#{a}"><span>{fx(x,0)}</span><i></i><b>{pg.get(a,"")}</b></a>' for n,x,a in toc)+'</div>'
    return f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>{M["titulo"]} · PMGO Semana {M["sem"]} Meta {M["meta"]}</title><style>{CSS}</style>{CAPA}{t}{corpo}</html>'
def render(pg):
    open(D+'/_t.html','w',encoding='utf8').write(doc(pg)); subprocess.run(['node','-e',f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();await p.goto('file://{D}/_t.html');await p.pdf({{path:'{D}/_t.pdf',preferCSSPageSize:true,printBackground:true,outline:true,tagged:true}});await b.close()}})()"],check=True)
    d=fitz.open(D+'/_t.pdf'); return d,{k:v['page']+1 for k,v in d.resolve_names().items()}
# caixas curtas nao se partem entre paginas
def curta(x):
    j=next((k for k in range(x+1,len(H)) if H[k]=='</div>'),x); return len(re.sub('<[^>]+>','',''.join(H[x:j])))<650
for x,h_ in enumerate(H):
    if h_.startswith('<div class="bx ') and curta(x): H[x]=h_.replace('class="bx ','class="bx cu ',1)
json.dump(dict(meta=M['meta'],mat=M['mat'],titulo=M['titulo'],qs=TQ,fc=FC),open(f"{D}/dados_{M['meta']}.json",'w'),ensure_ascii=False)
d,pg=render({}); d,p2=render(pg)
if p2!=pg: d,p2=render(p2)
faltam=[a for _,_,a in toc if a not in p2]; assert not faltam,faltam
# ---------- fundo, cabecalho, rodape e campos
F=os.path.expanduser('~/.fonts/'); NAV=(.17,.29,.45); CR=(1,.996,.965); W,Hh=d[0].rect.br
nq=0;campos=[];VI=set()
for n,p in enumerate(d):
    p.wrap_contents()
    if n:
        p.draw_rect(fitz.Rect(0,0,W,34),color=None,fill=NAV); p.draw_rect(fitz.Rect(0,34,W,35.6),color=None,fill=(.85,.75,.49))
        p.insert_text((42,21),f"PMGO · {M['mat'].upper()} · SEMANA {M['sem']} · META {M['meta']}",fontsize=6.6,fontname='pr',fontfile=F+'Poppins-Regular.ttf',color=(1,1,1))
        t='PROFESSOR VANILDO'; f=fitz.Font(fontfile=F+'Poppins-Bold.ttf'); p.insert_text((W-42-f.text_length(t,6.6),21),t,fontsize=6.6,fontname='pb',fontfile=F+'Poppins-Bold.ttf',color=(1,1,1))
        p.draw_line((42,Hh-38),(W-42,Hh-38),color=(.75,.8,.88),width=.6)
        g=(.35,.4,.5)
        p.insert_text((42,Hh-28),'Material autoral · Professor Vanildo · Mentoria Mentes Superiores · Preparação PMGO',fontsize=5.6,fontname='pr',color=g,fontfile=F+'Poppins-Regular.ttf')
        p.insert_text((42,Hh-20),'© 2026. Obra protegida pela Lei nº 9.610/1998. Uso pessoal do aluno; proibida a reprodução ou venda sem autorização do autor.',fontsize=5.6,fontname='pr',color=g,fontfile=F+'Poppins-Regular.ttf')
        u='‹ Sumário'; x0=W-42-f.text_length('PROFESSOR VANILDO',6.6)-24-f.text_length(u,6.6); p.insert_text((x0,21),u,fontsize=6.6,fontname='pb',fontfile=F+'Poppins-Bold.ttf',color=(.95,.87,.63)); p.insert_link(dict(kind=fitz.LINK_GOTO,page=1,to=fitz.Point(0,0),**{'from':fitz.Rect(x0-6,4,x0+f.text_length(u,6.6)+6,32)}))
        t=f'{n+1} de {len(d)}'; p.insert_text((W-42-f.text_length(t,8),Hh-24),t,fontsize=8,fontname='pb',fontfile=F+'Poppins-Bold.ttf',color=NAV)
        p.draw_rect(p.rect,color=None,fill=CR,overlay=False)
    wd=[]
    for l in p.get_links():
        u=l.get('uri','') or ''
        if re.match(r'https://(mk|rs|pl|ck)\.x/',u): wd.append((u,l['from'])); p.delete_link(l)
    un={}
    for u,r in wd: un[u]=un[u]|r if u in un else r
    for u,r in un.items():
        if u in VI: continue
        VI.add(u)
        w=fitz.Widget(); w.rect=r; a=u.split('/')[3:]
        if u.startswith('https://ck'):
            m=min(r.width,r.height,13)/2; cx,cy=(r.x0+r.x1)/2,(r.y0+r.y1)/2; w.rect=fitz.Rect(cx-m,cy-m,cx+m,cy+m); w.field_type=fitz.PDF_WIDGET_TYPE_CHECKBOX; w.field_name='k_'+a[0]; w.field_label='Marcar'; w.field_value=False; w.border_width=0; w.text_color=NAV
        elif u.startswith('https://rs'):
            w.field_type=fitz.PDF_WIDGET_TYPE_TEXT; w.field_name='r_'+a[0]; w.field_label='Resultado '+a[0].replace('_','-'); w.text_fontsize=9; w.field_flags=1; w.field_value=''; w.text_color=(.55,.27,.31); w.border_width=0
        else:
            w.field_type=fitz.PDF_WIDGET_TYPE_BUTTON; w.field_flags=65536; w.border_width=0; w.button_caption=''
            if a[0]=='limpa': w.field_name='b_limpa'; w.field_label='Limpar respostas'; w.script='if(app.alert("Apagar todas as respostas deste PDF?",2,2)==4){for(var i=0;i<this.numFields;i++){var n=this.getNthFieldName(i);if(n.substr(0,2)=="r_")this.getField(n).value="";}}'
            elif a[0]=='calc' or a[0][0]=='c': cp='' if a[0]=='calc' else 'C'+a[0][1:]+'_'; dst='r_PLACAR' if not cp else 'r_CAP'+a[0][1:]; w.field_name='b_calc' if not cp else 'b_cap'+a[0][1:]; w.field_label='Calcular placar'; w.script='var t=0,c=0;for(var i=0;i<this.numFields;i++){var n=this.getNthFieldName(i);if(n.indexOf("r_%s")==0&&/^r_C\\d\\d_/.test(n)){var v=String(this.getField(n).value);if(v){t++;if(v.indexOf("ACERTOU")>=0)c++;}}}this.getField("%s").value=t?(c+" de "+t+" respondidas = "+Math.round(c*100/t)+"%%"):"Responda alguma questao antes.";'%(cp,dst)
            else:
                k,l,g_=a; ok=l==g_; nome={'C':'CERTO','E':'ERRADO'}.get(g_,g_) if not any(('/'+k+'/A/') in x[0] for x in wd) else g_
                w.field_name=f'b_{k}_{l}'; w.field_label=f'Questão {k.replace("_","-")}, marcar {l}'; w.script=f'var f=this.getField("r_{k}");f.value="{"VOC\\u00ca ACERTOU! A resposta" if ok else "VOC\\u00ca ERROU. A resposta correta"} \\u00e9 {nome}.";f.textColor={"[\"RGB\",0.18,0.42,0.3]" if ok else "[\"RGB\",0.56,0.27,0.31]"};'; nq+=1
        p.add_widget(w)
d.set_metadata({'title':f"PMGO · Semana {M['sem']} · Meta {M['meta']} · {M['titulo']}",'author':'Professor Vanildo · Mentoria Mentes Superiores','subject':M['mat'],'keywords':f"PMGO, Soldado, CFO, {M['mat']}, {M['titulo']}"})
d.set_pagemode('UseOutlines'); d.set_language('pt-BR'); d.xref_set_key(d.pdf_catalog(),'ViewerPreferences','<</DisplayDocTitle true>>')
d.subset_fonts(); d.save(out,garbage=4,deflate=True,deflate_fonts=True,use_objstms=1)
import leitor; leitor.grava(D,M,CAPA,H,toc,fx)
print(out,len(d),'pgs',nq,'botoes',round(os.path.getsize(out)/1e6,2),'MB')
