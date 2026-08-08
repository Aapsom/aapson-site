#!/usr/bin/env python3
"""Probe read-only do site da Mentoria IA (aapson-site).

Recriado 23/07 (ciclo 20) — o probe original sumiu do disco (drift).
Checks:
  1. HTTP 200 na pagina mentoria ao vivo.
  2. Precos travados (MEN-01): R$250 e R$1.500 presentes.
  3. Zero claims proibidos (garantia de resultado, numeros inventados).
  4. DRIFT-GUARD local opcional: se MENTORIA_LOCAL_HTML apontar para o
     mentoria.html da working copy, valida a Regra Fixa '8+' (deve ter
     exatamente 3 ocorrencias: ring-badge + 2x marquee) e os precos.
Nao escreve nada. Exit 0 = VALIDADO, 1 = FALHA.
"""
import os
import re
import sys
import urllib.request

URLS = [
    os.environ.get("MENTORIA_URL", "https://aapson.com.br/mentoria.html"),
    "https://aapsom.github.io/aapson-site/mentoria.html",  # fallback GitHub Pages
]
CLAIMS_PROIBIDOS = [
    r"garantia de resultado",
    r"\bgarantias?\s+de\s+(resultados?|sucesso|aprova\w+|vagas?|empregos?|promo\w+|contrata\w+|retorno|ROI)\b",
    r"garantimos",
    r"100% de aprova",
    r"\bROI garantido\b",
    r"resultados? garantidos?",
    r"\b(sucesso|aprova\w+|vagas?|empregos?|promo\w+|contrata\w+)\s+garantid[oa]s?\b",
    r"\b(asseguramos|prometemos)\b[^.!?]{0,40}\b(resultados?|sucesso|aprova\w+|vagas?|empregos?|promo\w+|contrata\w+|retorno|ROI)\b",
    # conjugacao 3a pessoa/gerundio: "o metodo garante sua promocao", "garantem a vaga"
    # "vaga na turma/mentoria/programa" e MATRICULA (garantir inscricao), nao promessa
    # de resultado -> excluida por lookahead (POS-11).
    r"\bgarant(e|em|indo|ir\w*)\b[^.!?]{0,40}\b(resultados?|sucesso|aprova\w+|"
    r"vagas?(?!\s+(na|no|em|de|da|do)\s+(turma|mentoria|programa|grupo|lote))|"
    r"empregos?|promo\w+|contrata\w+|retorno|ROI)\b",
    # copula: "sua promocao esta garantida", "a vaga e/fica/sera garantida"
    r"\b(resultados?|sucesso|aprova\w+|vagas?|empregos?|promo\w+|contrata\w+|retorno|ROI)\b[^.!?]{0,30}\b(esta|est\w+|e|eh|é|fica\w*|ser\w+|continua\w*)\s+garantid[oa]s?\b",
    # participio sinonimo: "sua vaga assegurada", "o resultado esta assegurado/prometido"
    r"\b(resultados?|sucesso|aprova\w+|vagas?|empregos?|promo\w+|contrata\w+|retorno|ROI)\b[^.!?]{0,30}\b(assegurad|prometid)[oa]s?\b",
    # multiplicacao de resultado/renda: "dobre seu salario", "triplique o faturamento",
    # "3x mais clientes". O grep manual do MEN-04 ja olhava "dobr" — agora e automatico.
    r"\b(dobr\w+|tripl\w+|quadrupl\w+|multipliqu\w+|multiplic\w+|\d+\s*x)\b[^.!?]{0,40}\b(salari\w+|renda|faturamento|receitas?|lucros?|resultados?|clientes?|retorno|ROI|vagas?|promo\w+)\b",
    # percentual absoluto de resultado: "100% de sucesso", "100% dos alunos sao promovidos".
    # So "100% de aprova" era pego. Nao pega "100% online/gravado/pratico" (formato, nao resultado).
    r"\b(100|cem)\s*%\s*(de|dos?|das?)\b[^.!?]{0,40}\b(sucesso|aprova\w+|resultados?|vagas?|empregos?|promo\w+|contrata\w+|alunos?|mentorad\w+|clientes?)\b",
    # ganho percentual prometido: "aumente em 40% sua renda", "aumento de 50% no salario",
    # "renda 30% maior". Objeto restrito a DINHEIRO/CARREIRA de proposito: a promessa
    # legitima do M6 e sobre TEMPO ("corta >=30% do tempo de spec") e nao pode ser pega.
    r"\b(aument\w+|ganh\w+|elev\w+|cresc\w+|ampli\w+)\b[^.!?]{0,20}\d+\s*%[^.!?]{0,30}\b(salari\w+|renda|faturamento|receitas?|lucros?|clientes?|retorno|ROI|vagas?|promo\w+)\b",
    r"\b(salari\w+|renda|faturamento|receitas?|lucros?|clientes?|retorno|ROI)\b[^.!?]{0,20}\d+\s*%\s*(a\s*)?(mais|maior\w*|acima)\b",
    # PRAZO prometido de resultado: "em 30 dias voce estara empregado",
    # "promocao em 60 dias", "primeiro cliente em 15 dias". O objeto e restrito a
    # RESULTADO de carreira/venda: prazo de ENTREGA/formato ("material em 7 dias",
    # "em 4 sessoes voce monta sua estrutura") continua permitido (POS-10).
    r"\bem\s+\d+\s*(dias?|semanas?|meses?|anos?)\b[^.!?]{0,40}\b(empregad\w+|contrata\w+|promovid\w+|aprovad\w+|primeiro\s+cliente)\b",
    r"\b(empregos?|vagas?|promo\w+|contrata\w+|aprova\w+|primeiro\s+cliente|resultados?)\b[^.!?]{0,30}\bem\s+\d+\s*(dias?|semanas?|meses?)\b",
    # FUTURO CATEGORICO de resultado: "voce vai ser promovido", "vc sera contratado",
    # "voce estara empregado" (sem prazo, entao NEG-21 nao pega). "vaga na turma/programa"
    # e matricula, nao resultado -> excluida por lookahead (POS-11).
    r"\b(voce|voc\w|vc)\s+(vai|ira|ir\w|sera|ser\w|estara|estar\w|consegue|conseguir\w*)\b[^.!?]{0,40}"
    r"\b(empregad\w+|contrata\w+|promovid\w+|aprovad\w+|empregos?|promo\w+|primeiro\s+cliente|"
    r"vagas?(?!\s+(na|no|em|de|da|do)\s+(turma|mentoria|programa|grupo|lote)))\b",
    # CERTEZA absoluta: "com certeza sua promocao", "sem duvida a vaga e sua".
    r"\b(com\s+certeza|certamente|sem\s+d\w*vida|garantidamente)\b[^.!?]{0,40}"
    r"\b(empregad\w+|contrata\w+|promovid\w+|aprovad\w+|empregos?|promo\w+|sucesso|resultados?|primeiro\s+cliente)\b",
    # SUPERLATIVO de superioridade de mercado (risco CONAR art. 27 - comprovacao):
    # "a melhor mentoria de IA do Brasil", "o curso mais avancado do pais",
    # "programa numero 1 do mercado". Exige TRIPLA: superlativo + substantivo-produto
    # + complemento geografico/mercado -> superlativo interno ("o melhor de mim",
    # "a melhor mentoria para o SEU momento") nao e claim de mercado e passa.
    # Duas ordens porque pt-BR aceita ambas (super->produto e produto->super).
    r"\b(melhor(es)?|maior(es)?|mais\s+complet\w+|mais\s+avancad\w+|n[uú]mero\s*1|"
    r"n[ºo°]\s*1|unic[oa]s?|exclusiv[oa]s?)\b[^.!?]{0,40}"
    r"\b(mentorias?|formac\w+|programas?|cursos?|treinamentos?|consultorias?|metodos?)\b"
    r"[^.!?]{0,30}\b(do|da|no|na)\s+(brasil|mercado|pa[ií]s|mundo|setor|segmento)\b",
    r"\b(mentorias?|formac\w+|programas?|cursos?|treinamentos?|consultorias?|metodos?)\b"
    r"[^.!?]{0,40}\b(melhor(es)?|maior(es)?|mais\s+complet\w+|mais\s+avancad\w+|"
    r"n[uú]mero\s*1|n[ºo°]\s*1|unic[oa]s?|exclusiv[oa]s?)\b"
    r"[^.!?]{0,30}\b(do|da|no|na)\s+(brasil|mercado|pa[ií]s|mundo|setor|segmento)\b",
]
falhas = []


def texto_plano(s):
    """Remove tags/entidades e colapsa espacos: claim fatiado por markup
    (ex.: 'garantia <strong>de vaga</strong>') passa a ser detectavel.
    Nao poupa script/style de proposito: claim em JS pode virar DOM."""
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", s)

# 1+2+3: live (tenta cada URL; primeira que responder vale)
html, status, url_ok, last_err = None, None, None, None
for URL in URLS:
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "aapson-probe/1.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            status = r.status if r.status is not None else 200  # file:// => None
            html = r.read().decode("utf-8", "replace")
        url_ok = URL
        break
    except Exception as e:
        last_err = f"erro ao acessar {URL}: {e}"
if html is None:
    falhas.append(last_err or "nenhuma URL acessivel")
else:
    if status != 200:
        falhas.append(f"HTTP {status} em {url_ok}")
    else:
        print(f"[OK] HTTP 200 {url_ok} ({len(html)} bytes)")
    for num in ("250", "1.500"):
        if re.search(r"R\$\s*" + re.escape(num), html):
            print(f"[OK] preco presente: R$ {num}")
        else:
            falhas.append(f"preco ausente no live: R$ {num}")
    alvo = html + "\n" + texto_plano(html)
    claims_hit = [pat for pat in CLAIMS_PROIBIDOS if re.search(pat, alvo, re.I)]
    if claims_hit:
        for pat in claims_hit:
            falhas.append(f"claim proibido no live: {pat}")
    else:
        print("[OK] 0 claims proibidos no live")

# 4: drift-guard local (opcional)
local = os.environ.get("MENTORIA_LOCAL_HTML")
if local and os.path.isfile(local):
    txt = open(local, encoding="utf-8", errors="replace").read()
    n8 = txt.count("8+")
    if n8 == 3:
        print("[OK] Regra Fixa '8+' local = 3 (ring + 2x marquee)")
    else:
        falhas.append(f"DRIFT local: '8+' aparece {n8}x (esperado 3) em {local}")
    for num in ("250", "1.500"):
        if not re.search(r"R\$\s*" + re.escape(num), txt):
            falhas.append(f"preco ausente na working copy: R$ {num}")
    alvo_local = txt + "\n" + texto_plano(txt)
    local_hit = [pat for pat in CLAIMS_PROIBIDOS if re.search(pat, alvo_local, re.I)]
    if local_hit:
        for pat in local_hit:
            falhas.append(f"claim proibido na working copy: {pat}")
    else:
        print("[OK] 0 claims proibidos na working copy")

if falhas:
    print("FALHA:")
    for f in falhas:
        print(" -", f)
    sys.exit(1)
print("VALIDADO")
sys.exit(0)
