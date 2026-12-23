#!/usr/bin/env python3
"""Medições da auditoria de apostilas.

  python3 ferramentas/auditar.py pdf APOSTILA.pdf        gabarito, alternativas, marcadores, links
  python3 ferramentas/auditar.py lei LEI.txt [ANO]       alterações desde ANO, por artigo
  python3 ferramentas/auditar.py teste                   autoteste

LEI.txt é o texto compilado do Planalto salvo em arquivo. Requer pdftotext e pypdf (só para "pdf").
"""
import re
import subprocess
import sys
from collections import Counter

# shortcut: lê só o formato "(X037) — Gabarito Oficial: Letra B"; ampliar se o modelo mudar.
GABARITO = re.compile(r"\((X\d{3})\) — Gabarito[^:\n]*: Letra ([A-E])")
SECO = re.compile(r"\b([ANB]\d{2,3}) ([A-E])\*?\s{3,}")
NORMA = re.compile(
    r"\bArt\. ?(\d+[\d.]*(?:-[A-Z]+)?)"
    r"|((?:Lei(?: Complementar)?|Emenda Constitucional|Medida Provisória) n ?[ºo°]\.? ?[\d.]+),? de (20\d\d)"
    r"|\b((?:ADI|ADIN|ADPF|ADC) ?n?º? ?\d[\d.]*)")


def questoes(texto):
    """[(id, letra correta, {letra: tamanho})] para as questões com cinco alternativas."""
    saida = []
    for qid, certa in dict(GABARITO.findall(texto)).items():
        m = re.search(rf"\({qid}\) ·[^\n]*\n(.*?)(?=\n\s*Quest[ãa]o \d\d \(X|PARTE \d|\Z)", texto, re.S)
        if not m:
            continue
        corpo = re.sub(r"MENTORIA MENTES.*|.*Caderno Complementar v4.*", "", m[1])
        alt = re.findall(r"\n\s*\(([A-E])\)(.*?)(?=\n\s*\([A-E]\)|\Z)", "\n" + corpo, re.S)
        tam = {a: len(" ".join(t.split())) for a, t in alt}
        if len(tam) == 5:
            saida.append((qid, certa, tam))
    return saida


def alteracoes(texto, ano):
    """{norma: [artigos]} citadas nas anotações do texto compilado, a partir de `ano`."""
    texto = " ".join(texto.replace("\\", "").split())
    artigo, saida = "início", {}
    for m in NORMA.finditer(texto):
        if m[1]:
            artigo = m[1].rstrip(".")
        elif m[4] or int(m[3]) >= ano:
            nome = m[4] or f"{m[2]}/{m[3]}"
            if artigo not in saida.setdefault(nome, []):
                saida[nome].append(artigo)
    return saida


def auditar_pdf(caminho):
    from pypdf import PdfReader
    texto = subprocess.run(["pdftotext", "-layout", caminho, "-"], capture_output=True, text=True, check=True).stdout
    pdf = PdfReader(caminho)
    print(f"Páginas: {len(pdf.pages)} | marcadores: {len(pdf.outline)} | "
          f"PDF com tags: {'/StructTreeRoot' in pdf.trailer['/Root']}")
    for nome, letras in (("Gabarito seco (A/N/B)", [l for _, l in SECO.findall(texto)]),
                         ("Caderno (X)", [l for _, l in GABARITO.findall(texto)])):
        if letras:
            print(f"{nome}: {len(letras)} |", ", ".join(f"{k} {v} ({v / len(letras):.0%})"
                                                          for k, v in sorted(Counter(letras).items())))
    qs = questoes(texto)
    if qs:
        longa = sum(t[c] > max(v for k, v in t.items() if k != c) for _, c, t in qs)
        print(f"Correta é a alternativa mais longa em {longa} de {len(qs)} questões (acaso: cerca de 1 em 5)")
    links = {a.get_object()["/A"]["/URI"] for p in pdf.pages for a in p.get("/Annots") or []
             if "/URI" in a.get_object().get("/A", {})}
    print(f"Links externos distintos: {len(links)} (não testados)")
    for url in sorted(links):
        print("  ", url)


def teste():
    t = ("\n Questão 01 (X001) · FGV\n Enunciado:\n (A) um\n (B) bem maior que as outras\n (C) dois\n (D) tres\n (E) seis\n"
         "\nPARTE 3\n Questão 01 (X001) — Gabarito Oficial: Letra B · FGV\n")
    (qid, certa, tam), = questoes(t)
    assert (qid, certa, tam["A"], max(tam, key=tam.get)) == ("X001", "B", 2, "B")
    lei = "Art. 103 - x (Lei nº 7.209, de 11.7.1984) (Incluído pela Lei nº 15.438, de 2026) Art. 121-A. y (Lei nº 14.994, de 2024)"
    assert alteracoes(lei, 2025) == {"Lei nº 15.438/2026": ["103"]}
    assert alteracoes(lei, 2024)["Lei nº 14.994/2024"] == ["121-A"]
    print("ok")


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else ""
    if modo == "teste":
        teste()
    elif modo == "pdf" and len(sys.argv) == 3:
        auditar_pdf(sys.argv[2])
    elif modo == "lei" and len(sys.argv) in (3, 4):
        with open(sys.argv[2], encoding="utf-8") as arq:
            achados = alteracoes(arq.read(), int(sys.argv[3]) if len(sys.argv) == 4 else 2022)
        for norma, artigos in achados.items():
            print(f"{norma}: arts. {', '.join(artigos)}")
    else:
        sys.exit(__doc__)
