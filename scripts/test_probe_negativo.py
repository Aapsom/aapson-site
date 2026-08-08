#!/usr/bin/env python3
"""Teste negativo/positivo do probe verificar_site_mentoria.py (ciclo 22).

Nao toca na rede: usa MENTORIA_URL=file://... para servir HTML controlado.
Casos (44 na lista CASOS + 4 blocos NEG-3/POS-2/NEG-8/NEG-10 = 49 no total):
  NEG-1: claim "garantia de resultado" => exit 1.
  NEG-2: sem preco R$250 => exit 1.
  NEG-4: sem in-company R$1.500 => exit 1.
  NEG-5: claim "ROI garantido" => exit 1.
  NEG-6: claim "garantimos" => exit 1.
  NEG-7: claim "100% de aprova" => exit 1.
  NEG-9: claim "resultados garantidos" (inversao de ROI garantido) => exit 1.
  NEG-11: claim "vaga garantida" (familia sucesso/aprovacao/vaga/promocao) => exit 1.
  NEG-12: claim "garantia de vaga" (inversao de NEG-11) => exit 1.
  NEG-12b: claim "garantias de promocao" => exit 1.
  NEG-14: claim fatiado por markup "garantia <strong>de vaga</strong>" => exit 1.
  NEG-14b: claim fatiado "resultados <em>garantidos</em>" => exit 1.
  POS-3: texto legitimo com tags (sem claim) => exit 0 (guarda falso-positivo).
  NEG-15: claim "garante sua promocao" (conjugacao 3a pessoa) => exit 1.
  NEG-15b: claim "garantindo a vaga" (gerundio) => exit 1.
  POS-4: "garante material atualizado" (objeto nao-resultado) => exit 0.
  POS-1: HTML limpo com precos MEN-01 => exit 0.
  NEG-3: drift-guard local '8+' 2x (de menos) => exit 1.
  POS-2: drift-guard local '8+' 3x (esperado) => exit 0.
  NEG-8: drift-guard local '8+' 4x (de mais) => exit 1.
  NEG-10: claim proibido so na working copy (live limpo) => exit 1.
Exit 0 = todos os casos passaram.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE = os.path.join(HERE, "verificar_site_mentoria.py")

BASE_OK = "<html><body>Mentoria IA. R$250/sessao. In-company R$1.500/turma.</body></html>"

CASOS = [
    ("NEG-1 claim proibido", BASE_OK.replace("Mentoria IA.", "Mentoria IA com garantia de resultado."), 1),
    ("NEG-2 preco ausente", "<html><body>Mentoria IA. In-company R$1.500/turma.</body></html>", 1),
    ("NEG-4 in-company ausente", "<html><body>Mentoria IA. R$250/sessao.</body></html>", 1),
    ("NEG-5 claim ROI garantido", BASE_OK.replace("Mentoria IA.", "Mentoria IA com ROI garantido."), 1),
    ("NEG-6 claim garantimos", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Garantimos o dobro."), 1),
    ("NEG-7 claim 100% de aprova", BASE_OK.replace("Mentoria IA.", "Mentoria IA com 100% de aprovacao."), 1),
    ("NEG-9 claim resultados garantidos", BASE_OK.replace("Mentoria IA.", "Mentoria IA com resultados garantidos."), 1),
    ("NEG-11 claim vaga garantida", BASE_OK.replace("Mentoria IA.", "Mentoria IA com vaga garantida."), 1),
    ("NEG-11b claim promocao garantida", BASE_OK.replace("Mentoria IA.", "Mentoria IA com promocao garantida."), 1),
    ("NEG-12 claim garantia de vaga", BASE_OK.replace("Mentoria IA.", "Mentoria IA com garantia de vaga."), 1),
    ("NEG-12b claim garantias de promocao", BASE_OK.replace("Mentoria IA.", "Mentoria IA com garantias de promocao."), 1),
    ("NEG-13 claim asseguramos resultados", BASE_OK.replace("Mentoria IA.", "Mentoria IA: asseguramos os resultados."), 1),
    ("NEG-13b claim prometemos promocao", BASE_OK.replace("Mentoria IA.", "Mentoria IA: prometemos sua promocao."), 1),
    ("NEG-14 claim fatiado por markup", BASE_OK.replace("Mentoria IA.", "Mentoria IA com garantia <strong>de vaga</strong>."), 1),
    ("NEG-14b claim fatiado resultados/garantidos", BASE_OK.replace("Mentoria IA.", "Mentoria IA: resultados <em>garantidos</em>."), 1),
    ("POS-3 tags sem claim", BASE_OK.replace("Mentoria IA.", "Mentoria <strong>IA</strong> sem promessa de <em>vaga</em>."), 0),
    ("NEG-15 claim garante promocao", BASE_OK.replace("Mentoria IA.", "Mentoria IA: o metodo garante sua promocao."), 1),
    ("NEG-15b claim garantindo a vaga", BASE_OK.replace("Mentoria IA.", "Mentoria IA, garantindo a vaga desejada."), 1),
    ("POS-4 garante sem objeto de resultado", BASE_OK.replace("Mentoria IA.", "Mentoria IA. O metodo garante material atualizado e trilha pratica."), 0),
    ("NEG-16 copula promocao esta garantida", BASE_OK.replace("Mentoria IA.", "Mentoria IA: sua promocao esta garantida."), 1),
    ("NEG-16b copula vaga fica garantida", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Ao fim do programa a vaga fica garantida."), 1),
    ("POS-5 copula com objeto nao-resultado", BASE_OK.replace("Mentoria IA.", "Mentoria IA. O acesso ao material fica garantido por 12 meses."), 0),
    ("NEG-17 participio vaga assegurada", BASE_OK.replace("Mentoria IA.", "Mentoria IA: sua vaga assegurada."), 1),
    ("NEG-17b participio resultado prometido", BASE_OK.replace("Mentoria IA.", "Mentoria IA. O resultado esta prometido no contrato."), 1),
    ("POS-6 participio com objeto nao-resultado", BASE_OK.replace("Mentoria IA.", "Mentoria IA. O suporte por email esta assegurado."), 0),
    ("NEG-18 multiplicacao dobre seu salario", BASE_OK.replace("Mentoria IA.", "Mentoria IA: dobre seu salario em 90 dias."), 1),
    ("NEG-18b multiplicacao 3x mais clientes", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Tenha 3x mais clientes."), 1),
    ("NEG-18c multiplicacao triplique o faturamento", BASE_OK.replace("Mentoria IA.", "Mentoria IA: triplique o faturamento da consultoria."), 1),
    ("NEG-18d multiplicacao 5 x mais retorno", BASE_OK.replace("Mentoria IA.", "Mentoria IA: ate 5 x mais retorno sobre o investimento."), 1),
    ("POS-7 multiplicacao sem objeto de resultado", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Sao 4 sessoes de 2x por semana, com material dobrado em PDF."), 0),
    ("NEG-19 percentual 100% de sucesso", BASE_OK.replace("Mentoria IA.", "Mentoria IA com 100% de sucesso."), 1),
    ("NEG-19b percentual 100% dos alunos promovidos", BASE_OK.replace("Mentoria IA.", "Mentoria IA: 100% dos alunos sao promovidos."), 1),
    ("NEG-19c percentual cem por cento de aprovacao", BASE_OK.replace("Mentoria IA.", "Mentoria IA: 100 % de aprovacao nas bancas."), 1),
    ("POS-8 percentual de formato (nao resultado)", BASE_OK.replace("Mentoria IA.", "Mentoria IA 100% online e 100% pratica, com aulas gravadas."), 0),
    ("NEG-20 ganho percentual aumente 40% a renda", BASE_OK.replace("Mentoria IA.", "Mentoria IA: aumente em 40% sua renda de consultor."), 1),
    ("NEG-20b ganho percentual aumento de 50% no salario", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Aumento de 50% no salario apos o programa."), 1),
    ("NEG-20c ganho percentual renda 30% maior", BASE_OK.replace("Mentoria IA.", "Mentoria IA: renda 30% maior no primeiro ano."), 1),
    ("NEG-20d ganho percentual amplie 35% a receita", BASE_OK.replace("Mentoria IA.", "Mentoria IA: amplie em 35% sua receita de consultoria."), 1),
    ("POS-9 percentual de TEMPO (promessa M6 legitima)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Corta ao menos 30% do tempo de spec e entrega."), 0),
    ("NEG-21 prazo de resultado 'em 30 dias empregado'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: em 30 dias voce estara empregado."), 1),
    ("NEG-21b prazo 'promocao em 60 dias'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Consiga sua promocao em 60 dias."), 1),
    ("NEG-21c prazo 'primeiro cliente em 15 dias'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: primeiro cliente em 15 dias."), 1),
    ("NEG-21d prazo 'contratado por Big4 em 90 dias'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: em 90 dias voce sera contratado por uma Big4."), 1),
    ("POS-10 prazo de ENTREGA (formato, permitido)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Material entregue em 7 dias e em 4 sessoes voce monta sua estrutura."), 0),
    ("NEG-22 futuro categorico 'voce vai ser promovido'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: voce vai ser promovido na sua empresa."), 1),
    ("NEG-22b futuro 'vc sera contratado'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Ao fim, vc sera contratado por uma consultoria."), 1),
    ("NEG-22c futuro 'voce conseguira sua promocao'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: voce conseguira sua promocao."), 1),
    ("NEG-23 certeza 'com certeza sua promocao'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Com certeza sua promocao vem."), 1),
    ("NEG-23b certeza 'sem duvida o resultado'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: sem duvida o resultado aparece."), 1),
    ("NEG-22d futuro 'ira conseguir sua contratacao' (substantivo)", BASE_OK.replace("Mentoria IA.", "Mentoria IA: voce ira conseguir sua primeira contratacao como consultor."), 1),
    ("NEG-23c certeza 'sem duvida sua contratacao'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Sem duvida sua contratacao acontece."), 1),
    ("POS-11 vaga na turma (matricula, permitido)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Voce garante sua vaga na turma de agosto."), 0),
    ("POS-12 futuro sobre capacidade (nao resultado)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Voce vai montar sua propria estrutura de agente com RAG local."), 0),
    ("NEG-24 superlativo 'a melhor mentoria de IA do Brasil'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. A melhor mentoria de IA do Brasil."), 1),
    ("NEG-24b superlativo 'a maior formacao do pais'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: a maior formacao de consultores do pais."), 1),
    ("NEG-24c superlativo 'o programa mais completo do mercado'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. O mais completo programa de consultoria do mercado."), 1),
    ("NEG-25 exclusividade 'unico programa do mercado'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: unico programa com RAG local do mercado."), 1),
    ("NEG-25b ordem invertida 'curso mais avancado do pais'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. O curso mais avancado do pais."), 1),
    ("NEG-25c 'programa numero 1 do mercado'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: programa numero 1 de consultoria do mercado."), 1),
    ("POS-13 superlativo interno (nao claim de mercado)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. O melhor caminho para voce montar sua estrutura e comecar pelo diagnostico."), 0),
    ("POS-13b 'melhor mentoria para o SEU momento' (nao mercado)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. A melhor mentoria para o seu momento de carreira."), 0),
    ("POS-1 html limpo", BASE_OK, 0),
]

falhou = False
for nome, html, esperado in CASOS:
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html)
        path = f.name
    try:
        url = "file:///" + path.replace("\\", "/").lstrip("/")
        env = dict(os.environ, MENTORIA_URL=url)
        env.pop("MENTORIA_LOCAL_HTML", None)
        r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
        ok = r.returncode == esperado
        print(f"[{'OK' if ok else 'FALHA'}] {nome}: exit {r.returncode} (esperado {esperado})")
        if not ok:
            falhou = True
            print(r.stdout)
    finally:
        os.unlink(path)

# NEG-3: cobre o bloco 4 (drift-guard local). Live OK, mas working copy com
# Regra Fixa '8+' fora do esperado (2x em vez de 3) => probe DEVE sair 1.
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
    flive.write(BASE_OK)
    live_path = flive.name
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as floc:
    floc.write("<html>R$250 R$1.500 vagas 8+ turmas 8+</html>")  # 2x '8+', esperado 3
    local_path = floc.name
try:
    url = "file:///" + live_path.replace("\\", "/").lstrip("/")
    env = dict(os.environ, MENTORIA_URL=url, MENTORIA_LOCAL_HTML=local_path)
    r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
    ok = r.returncode == 1
    print(f"[{'OK' if ok else 'FALHA'}] NEG-3 drift-guard local ('8+' 2x): exit {r.returncode} (esperado 1)")
    if not ok:
        falhou = True
        print(r.stdout)
finally:
    os.unlink(live_path)
    os.unlink(local_path)

# POS-2: drift-guard local no caminho feliz. Live OK + working copy com
# Regra Fixa '8+' exatamente 3x e precos => probe DEVE sair 0.
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
    flive.write(BASE_OK)
    live_path = flive.name
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as floc:
    floc.write("<html>R$250 R$1.500 ring 8+ marquee 8+ marquee 8+</html>")  # 3x '8+'
    local_path = floc.name
try:
    url = "file:///" + live_path.replace("\\", "/").lstrip("/")
    env = dict(os.environ, MENTORIA_URL=url, MENTORIA_LOCAL_HTML=local_path)
    r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
    ok = r.returncode == 0
    print(f"[{'OK' if ok else 'FALHA'}] POS-2 drift-guard local ('8+' 3x): exit {r.returncode} (esperado 0)")
    if not ok:
        falhou = True
        print(r.stdout)
finally:
    os.unlink(live_path)
    os.unlink(local_path)

# NEG-8: drift-guard local por EXCESSO. Live OK + working copy com '8+' 4x
# (duplicacao acidental de marquee) => probe DEVE sair 1. Antes so o lado
# "de menos" (NEG-3, 2x) era coberto; o lado "de mais" ficava cego.
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
    flive.write(BASE_OK)
    live_path = flive.name
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as floc:
    floc.write("<html>R$250 R$1.500 ring 8+ marquee 8+ marquee 8+ extra 8+</html>")  # 4x '8+'
    local_path = floc.name
try:
    url = "file:///" + live_path.replace("\\", "/").lstrip("/")
    env = dict(os.environ, MENTORIA_URL=url, MENTORIA_LOCAL_HTML=local_path)
    r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
    ok = r.returncode == 1
    print(f"[{'OK' if ok else 'FALHA'}] NEG-8 drift-guard local ('8+' 4x): exit {r.returncode} (esperado 1)")
    if not ok:
        falhou = True
        print(r.stdout)
finally:
    os.unlink(live_path)
    os.unlink(local_path)

# NEG-10: claim proibido SO na working copy (live limpo). Antes o bloco 4 nao
# checava claims => copy ruim passava local e so era pega depois do deploy.
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
    flive.write(BASE_OK)
    live_path = flive.name
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as floc:
    floc.write("<html>R$250 R$1.500 ring 8+ marquee 8+ marquee 8+ garantimos vaga</html>")
    local_path = floc.name
try:
    url = "file:///" + live_path.replace("\\", "/").lstrip("/")
    env = dict(os.environ, MENTORIA_URL=url, MENTORIA_LOCAL_HTML=local_path)
    r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
    ok = r.returncode == 1
    print(f"[{'OK' if ok else 'FALHA'}] NEG-10 claim proibido na working copy: exit {r.returncode} (esperado 1)")
    if not ok:
        falhou = True
        print(r.stdout)
finally:
    os.unlink(live_path)
    os.unlink(local_path)

sys.exit(1 if falhou else 0)
