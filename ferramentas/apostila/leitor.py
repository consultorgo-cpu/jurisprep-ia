"""leitor.py — gera a versao HTML completa e offline da apostila a partir dos mesmos blocos do PDF (chamado por motor.py)."""
import os,io,base64,html
AQ=os.path.dirname(os.path.abspath(__file__))
def logo(D):
    from PIL import Image
    im=Image.open(D+'/logo.png').convert('RGB'); im.thumbnail((420,420)); b=io.BytesIO(); im.save(b,'WEBP',quality=82)
    return 'data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
def gera(out,M,capa,H,toc,fx,D):
    nav=''.join(f'<a class="n{n}" href="#{a}">{fx(x,0)}</a>' for n,x,a in toc)
    css=open(AQ+'/estilo.css',encoding='utf8').read().replace('@page{','@page x{')
    t=open(AQ+'/leitor_modelo.html',encoding='utf8').read()
    for k,v in dict(TITULO=html.escape(f"{M['titulo']} · PMGO · Semana {M['sem']} · Meta {M['meta']}"),ID=f"s{M['sem']}m{M['meta']}",NOME=html.escape(M['titulo']),META=f"Semana {M['sem']} · Meta {M['meta']}",CSS=css,NAV=nav,CAPA=capa.replace('logo.png',logo(D)),CORPO=''.join(H)).items(): t=t.replace('{{'+k+'}}',v)
    assert '{{' not in t and '@@' not in t
    open(out,'w',encoding='utf8').write(t)
