#!/usr/bin/env python3
"""Probe read-only do site da Mentoria IA (aapson-site).

Recriado 23/07 (ciclo 20) — o probe original sumiu do disco (drift).
Checks:
  1. HTTP 200 na pagina mentoria ao vivo.
  2. Precos da oferta (Mentoria-3c/PRECO.md): R$490 e R$250 presentes;
     R$1.500 ausente (in-company sob consulta desde 06/11/2026).
     Excecao: com o curso "em preparacao" e valor "ainda nao definido", o R$490
     da turma antiga tem de estar AUSENTE; o R$250 do 1:1 continua exigido.
  3. Zero claims proibidos (garantia de resultado, numeros inventados).
  4. DRIFT-GUARD local opcional: se MENTORIA_LOCAL_HTML apontar para o
     mentoria.html da working copy, repete precos e claims nela. A Regra Fixa
     (teto de 8 anos) entra como claim proibido: a pagina pode nao citar anos.
Nao escreve nada. Exit 0 = VALIDADO, 1 = FALHA.
"""
import os
import re
import sys
import urllib.request

# O fallback GitHub Pages so vale para o alvo DEFAULT (producao). Se MENTORIA_URL
# for setado explicitamente (suite negativa usa file://), o fallback NAO entra:
# antes ele entrava, e todo caso com URL primaria quebrada de proposito caia na
# REDE REAL — o resultado passava a depender do site em producao em vez da logica
# sob teste (verde/vermelho por acidente de rede, e "nao toca na rede" era falso).
_alvo = os.environ.get("MENTORIA_URL")
URLS = [_alvo] if _alvo else [
    "https://aapson.com.br/mentoria.html",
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
    # VALOR EM R$ prometido como ganho: "fature R$10 mil por mes", "renda de R$15 mil",
    # "R$ 20 mil/mes de faturamento". Multiplicacao (dobre) e percentual ja eram pegos,
    # mas o valor ABSOLUTO em reais ficava cego. Precos da oferta (R$250/sessao,
    # R$1.500/turma) NAO casam: exigem termo de GANHO + periodicidade/preposicao,
    # nunca /sessao ou /turma (POS-14).
    r"\b(fatur\w+|lucr\w+|ganh\w+|sal[aá]ri\w+|renda)\b[^.!?]{0,40}"
    r"R\$\s*[\d\.,]+\s*(mil|milh\w+)?[^.!?]{0,15}(por|ao|/)\s*(m[eê]s|ano|semana|mensa\w+)",
    r"\b(sal[aá]ri\w+|renda|faturamento|lucros?|receitas?|ganhos?)\s+"
    r"(de|em|acima\s+de|a\s+partir\s+de)\s+R\$\s*[\d\.,]+",
    r"R\$\s*[\d\.,]+\s*(mil|milh\w+)?\s*(por|ao|/)\s*(m[eê]s|ano|mensa\w+)"
    r"[^.!?]{0,40}\b(fatur\w+|lucr\w+|ganh\w+|renda|sal[aá]ri\w+|receitas?)\b",
    # RISCO ZERO / SATISFACAO GARANTIDA (CDC art.37 + CONAR): "risco zero",
    # "matricule-se sem nenhum risco", "satisfacao garantida", "garantia total".
    # Reembolso real e DIREITO do consumidor (CDC art.49) e continua permitido
    # (POS-15) — o que e proibido e afirmar ausencia de risco / satisfacao certa.
    # "sem risco" so casa perto de investimento/matricula: "sem risco de vazar
    # dados" e afirmacao tecnica de seguranca, nao promessa comercial (POS-15b).
    r"\b(riscos?\s+zero|zero\s+(de\s+)?riscos?)\b",
    r"\bsem\s+(nenhum\s+|qualquer\s+|absolutamente\s+nenhum\s+)?riscos?\b[^.!?]{0,40}"
    r"\b(investimento|matr[ií]cula|matricul\w+|inscri\w+|compra|contrat\w+|pagamento|programa|mentoria)\b",
    r"\b(investimento|matr[ií]cula|matricul\w+|inscri\w+|compra|pagamento|compr\w+|assin\w+|inscrev\w+)\b"
    r"[^.!?]{0,30}\bsem\s+(nenhum\s+|qualquer\s+|algum\s+)?riscos?\b",
    # negacao explicita de risco COMERCIAL: "voce nao corre nenhum risco ao se
    # inscrever". Objeto tecnico ("nao ha risco de vazamento de dados") e
    # afirmacao de seguranca, nao promessa de venda -> excluido por lookahead.
    r"\bn[aã]o\s+\w{0,12}\s?(corre|h[aá]|existe|tem)\b[^.!?]{0,20}\briscos?\b"
    r"(?!\s+(de|do|da)\s+(vazamento|vazar|seguranca|dados|lock-?in|depend\w+|falha|erro|bug|downtime))",
    # satisfacao + garantida com adverbio/copula no meio ("plenamente garantida",
    # "sua satisfacao esta garantida") — o casamento adjacente ficava cego.
    r"\bsatisfa\w+\b[^.!?]{0,25}\bgarantid[oa]s?\b",
    r"\bgarantias?\s+(de\s+)?(satisfa\w+|total|absoluta|incondicional|irrestrita)\w*\b",
    # CREDENCIAL/AUTORIDADE FALSA (CDC art.37 §1o - publicidade enganosa por
    # afirmacao): a Mentoria 3c e formacao livre, NAO e curso reconhecido pelo
    # MEC nem equivale a pos/MBA. "certificado de participacao/conclusao" e
    # legitimo e continua passando (POS-16) — o que e proibido e vincular o
    # certificado a orgao regulador ou dizer que vale como titulo academico.
    r"\b(reconhecid|credenciad|autorizad|chancelad|homologad|certificad|avaliad)\w*\b"
    r"[^.!?]{0,30}\b(pelo|pela)\s+(MEC|minist[eé]rio|governo|CAPES|CFA|OAB|ANPD)\b",
    # "reconhecido pelos alunos/pelo mercado" e reputacao, nao credencial de
    # orgao regulador -> excluido por lookahead (POS-16c).
    r"\bcertificad\w+\b[^.!?]{0,30}\b(reconhecid\w+(?!\s+pel[oa]s?\s+"
    r"(alunos?|clientes?|mentorad\w+|mercado|comunidade|empresas?))|oficial|"
    r"v[aá]lido\s+como|validade\s+oficial|MEC)\b",
    r"\bdiplomas?\b[^.!?]{0,30}\b(reconhecid\w+|oficial|MEC|v[aá]lido)\b",
    r"\b(equivale|vale|conta)\b[^.!?]{0,20}\b(como|a|por)\s+(uma?\s+)?"
    r"(p[oó]s[\s-]?gradua\w+|p[oó]s|MBA|mestrado|especializa\w+\s+lato\s+sensu)\b",
    # ESCASSEZ / URGENCIA FALSA (CDC art.37 + CONAR art.27): "restam apenas 2
    # vagas", "vagas se esgotando", "so hoje", "ultima chance", "a oferta expira
    # hoje". Contagem/prazo que o PO nao consegue comprovar e pressao enganosa.
    # Capacidade REAL de metodo ("turma limitada a 8 participantes") e data de
    # calendario ("inscricoes ate 30 de setembro") sao factuais e passam
    # (POS-17/17b/17c) — o gatilho e vaga+contagem ou prazo-relampago, nao o
    # substantivo "limitada" sozinho.
    r"\b(ultim[ao]s?|restam?|restando|sobram?|faltam?)\s+(apenas\s+|somente\s+|s[oó]\s+|poucas?\s+)?"
    r"(\d+|poucas?|ultimas?)\s*(vagas?|lugares?|unidades?|ingressos?|assentos?)\b",
    # "limitad" foi REMOVIDO deste alternador em 09/08: derrubava o live real
    # ("Vagas limitadas" no mentoria.html), que e capacidade de metodo e nao
    # esgotamento fabricado — exatamente o que o comentario acima ja prometia
    # (POS-19). Contagem falsa continua pega por NEG-31 ("restam apenas 2 vagas").
    r"\bvagas?\s+((est[aã]\w*|s[aã]o|ficam?|v[aã]o)\s+)?(se\s+)?"
    r"(esgotand\w+|acabando|acabar|quase\s+esgotad\w+|esgotam|esgotar)\b",
    r"\b(s[oó]|apenas|somente)\s+(hoje|amanh[aã]|at[eé]\s+(hoje|meia[\s-]?noite)|"
    r"nas?\s+pr[oó]xim\w+\s+\d+\s*(horas?|minutos?))\b",
    r"\b([uú]ltim[ao]s?\s+(chance|oportunidade|dia|dias|horas?|vez)|agora\s+ou\s+nunca|"
    r"corra\s+antes\s+que)\b",
    r"\b(oferta|promo\w+|desconto|pre[cç]o|condi\w+|inscri\w+|lote)\b[^.!?]{0,30}"
    r"\b(expira|termina|acaba|encerra|fecha)\w*\s+(hoje|amanh[aã]|em\s+\d+\s*(horas?|minutos?))\b",
    # PROVA SOCIAL NAO COMPROVAVEL (CDC art.36 par.unico - onus da comprovacao +
    # CONAR art.27 §1o): "mais de 500 alunos ja foram promovidos", "+300
    # mentorados contratados", "todos os meus alunos foram promovidos". A
    # Mentoria 3c nao tem base de egressos auditavel — numero de PESSOAS
    # atendidas so pode virar claim se nao vier colado a RESULTADO de carreira.
    # Volume neutro ("mais de 500 alunos ja passaram pelas aulas", "atendi 40
    # profissionais") e capacidade ("turma de 8 alunos") continuam passando
    # (POS-18): o gatilho e contagem/quantificador + desfecho de carreira.
    r"(mais\s+de\s+|cerca\s+de\s+|\+\s*)?\b[\d\.]+\s*(mil\s+)?"
    r"(alunos?|mentorad\w+|clientes?|profissionais?|consultores?|empresas?|pessoas?)\b"
    r"[^.!?]{0,40}\b(promovid\w+|contratad\w+|aprovad\w+|empregad\w+|faturando|dobra\w+|conseguiram)\b",
    r"\b(promovid\w+|contratad\w+|aprovad\w+|empregad\w+)\b[^.!?]{0,20}"
    r"(mais\s+de\s+|cerca\s+de\s+|\+\s*)?[\d\.]+\s*(mil\s+)?"
    r"(alunos?|mentorad\w+|clientes?|profissionais?|consultores?)\b",
    r"\b(centenas|milhares|dezenas)\s+de\s+"
    r"(alunos?|mentorad\w+|clientes?|profissionais?|consultores?|empresas?)\b[^.!?]{0,40}"
    r"\b(promovid\w+|contratad\w+|aprovad\w+|empregad\w+|faturando|conseguiram|transformar\w*)\b",
    # universalizacao: "todos os meus alunos foram promovidos". "Todos os alunos
    # recebem o material" (entrega, nao resultado) nao casa — o desfecho e restrito.
    r"\btod[oa]s?\s+(os\s+|as\s+)?(nossos\s+|meus\s+)?(alunos?|mentorad\w+|clientes?)\b"
    r"[^.!?]{0,30}(foram\s+|s[aã]o\s+|j[aá]\s+)?"
    r"(promovid\w+|contratad\w+|aprovad\w+|empregad\w+|conseguiram)\b",
    # verbo de colocacao + contagem: "ja aprovamos 120 alunos", "colocamos 50
    # consultores no mercado". "Ja formei minha estrutura" nao casa (sem contagem+pessoa).
    r"\b(j[aá]\s+)?(ajud|form|aprov|promov|coloc|empreg)\w+\s+(mais\s+de\s+|cerca\s+de\s+)?"
    r"[\d\.]+\s*(mil\s+)?(alunos?|mentorad\w+|clientes?|profissionais?|consultores?)\b",
    # FACILIDADE FALSA / ESFORCO ZERO (CDC art.37 §1o - omissao de dado
    # essencial): a Mentoria 3c e METODO com pratica e HITL; prometer ausencia
    # de esforco/estudo/experiencia e enganoso e contradiz o M6. Gatilho:
    # negacao-de-esforco, "piloto automatico", "sem sair do sofa", ou
    # "do zero ao <expert> em N dias/semanas". Formato REAL passa:
    # "sem pre-requisito de programacao" e requisito tecnico (POS-20b),
    # "4 sessoes de 1h" e duracao (POS-20c), e "sem complicacao/burocracia"
    # e tom, nao promessa de resultado sem trabalho (POS-20d).
    r"\b(sem\s+(nenhum\s+|qualquer\s+)?(esfor[cç]\w+|trabalho\s+algum|precisar\s+"
    r"(estudar|praticar|se\s+dedicar)|estudar|dedica\w+)|"
    r"esfor[cç]o\s+zero|zero\s+(de\s+)?esfor[cç]o)\b",
    r"\b(no|em)\s+(piloto\s+autom[aá]tico|modo\s+autom[aá]tico)\b",
    r"\b(sem\s+sair\s+(do\s+(sof[aá]|lugar)|de\s+casa)\b.{0,40}"
    r"\b(fatur\w+|ganh\w+|lucr\w+|promo\w+|contrata\w+|resultados?)\b|"
    r"\b(fatur\w+|ganh\w+|lucr\w+|promo\w+|contrata\w+|resultados?)\b.{0,40}"
    r"\bsem\s+sair\s+(do\s+(sof[aá]|lugar)|de\s+casa)\b)",
    r"\b((em|com)\s+(poucos?|apenas\s+\d+|\d+)\s*(cliques?|minutos?)\b[^.!?]{0,40}"
    r"\b(resultados?|sucesso|fatur\w+|ganh\w+|promo\w+|contrata\w+|dominar?|dom[ií]ni\w+)\b|"
    r"\b(resultados?|sucesso|fatur\w+|ganh\w+|promo\w+|contrata\w+|dominar?|dom[ií]ni\w+)\b[^.!?]{0,40}"
    r"\b(em|com)\s+(poucos?|apenas\s+\d+|\d+)\s*(cliques?|minutos?)\b)\b",
    r"\bdo\s+zero\s+a[oe]?\s+"
    r"(expert|especialista|profissional|mestre|avancad\w+|s[eê]nior)\b[^.!?]{0,30}"
    r"\bem\s+\d+\s*(dias?|semanas?|horas?)\b",
    r"\b(f[aá]cil|simples|r[aá]pido|instant[aâ]ne\w+)\b[^.!?]{0,40}"
    r"\bsem\s+(nenhum(a)?\s+|qualquer\s+)?(esfor[cç]\w+|estudo|pr[aá]tica|experi[eê]ncia)\b",
    # REGRA FIXA: nunca declarar mais de 8 anos. A forma '8 anos' continua
    # permitida, e a pagina tambem pode nao citar anos de experiencia.
    r"\b8\+",
    r"\bmais\s+de\s+8\s+anos\b",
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
def em_preparacao(txt):
    """Curso anunciado sem preco: exige as DUAS marcas, para um texto solto nao desligar a checagem."""
    plano = texto_plano(txt)
    return bool(re.search(r"em prepara[cç][aã]o", plano, re.I)
                and re.search(r"valor ainda n[aã]o definid", plano, re.I))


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
    for num in ("250", "490"):
        tem = re.search(r"R\$\s*" + re.escape(num), html)
        if num == "490" and em_preparacao(html):
            if tem:
                falhas.append("live diz que o valor nao esta definido, mas mostra R$ 490")
            else:
                print("[OK] curso em preparacao, sem R$ 490 da turma antiga")
        elif tem:
            print(f"[OK] preco presente: R$ {num}")
        else:
            falhas.append(f"preco ausente no live: R$ {num}")
    if re.search(r"R\$\s*1\.500", html):
        falhas.append("preco antigo no live: R$ 1.500 (in-company agora e sob consulta)")
    alvo = html + "\n" + texto_plano(html)
    claims_hit = [pat for pat in CLAIMS_PROIBIDOS if re.search(pat, alvo, re.I)]
    if claims_hit:
        for pat in claims_hit:
            falhas.append(f"claim proibido no live: {pat}")
    else:
        print("[OK] 0 claims proibidos no live")

# 4: drift-guard local (opcional). Ausente => bloco nao se aplica.
# Mas se estiver SETADO e nao for arquivo (typo/arquivo movido/renomeado), isso
# antes desligava o drift-guard EM SILENCIO e o probe saia 0 (falso-verde: a
# guarda de copy deixava de rodar sem ninguem notar). Agora e falha explicita.
local = os.environ.get("MENTORIA_LOCAL_HTML")
if local and not os.path.isfile(local):
    falhas.append(f"MENTORIA_LOCAL_HTML setado mas nao e arquivo: {local}")
elif local:
    # Ancora o alvo no arquivo da Mentoria 3c: antes o bloco rodava contra
    # QUALQUER arquivo valido (ex.: mentoria.html de OUTRO PO no mesmo repo),
    # entao um MENTORIA_LOCAL_HTML apontado pro arquivo errado validava precos
    # e Regra Fixa de um produto alheio e o probe saia 0 "verde por acidente"
    # (mesmo vetor de falso-verde do caminho-inexistente corrigido no c66).
    # Agora so o basename exato 'mentoria.html' e aceito; outro arquivo => falha.
    if os.path.basename(local) != "mentoria.html":
        falhas.append(f"MENTORIA_LOCAL_HTML aponta para arquivo que nao e mentoria.html: {local}")
    else:
        txt = open(local, encoding="utf-8", errors="replace").read()
        for num in ("250", "490"):
            tem = re.search(r"R\$\s*" + re.escape(num), txt)
            if num == "490" and em_preparacao(txt):
                if tem:
                    falhas.append("working copy diz que o valor nao esta definido, mas mostra R$ 490")
            elif not tem:
                falhas.append(f"preco ausente na working copy: R$ {num}")
        if re.search(r"R\$\s*1\.500", txt):
            falhas.append("preco antigo na working copy: R$ 1.500 (in-company agora e sob consulta)")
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
