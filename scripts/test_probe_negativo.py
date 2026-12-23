#!/usr/bin/env python3
"""Teste negativo/positivo do probe verificar_site_mentoria.py (ciclo 22).

Nao toca na rede: usa MENTORIA_URL=file://... para servir HTML controlado.
Casos (44 na lista CASOS + 4 blocos NEG-3/POS-2/NEG-8/NEG-10 = 49 no total):
  NEG-1: claim "garantia de resultado" => exit 1.
  NEG-2: sem preco R$250 => exit 1.
  NEG-4: sem turma R$490 => exit 1.
  NEG-45/46: R$1.500 de volta (working copy/live) => exit 1.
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
  NEG-3: Regra Fixa, '8+' na working copy => exit 1.
  POS-2: working copy sem citar anos => exit 0.
  NEG-8: Regra Fixa, '8+' 4x => exit 1.
  NEG-10: claim proibido so na working copy (live limpo) => exit 1.
Exit 0 = todos os casos passaram.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE = os.path.join(HERE, "verificar_site_mentoria.py")


def _local_mentoria(corpo):
    """Grava `corpo` num arquivo chamado `mentoria.html` dentro de um dir
    temporario e devolve o path. O drift-guard do probe aceita SO o basename
    exato `mentoria.html` (ancora o alvo no produto da Mentoria 3c), entao o
    fixture local da suite PRECISA ter esse nome — nao um hash aleatorio."""
    d = tempfile.mkdtemp(prefix="mentoria_probe_")
    p = os.path.join(d, "mentoria.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write(corpo)
    return p


BASE_OK = "<html><body>Mentoria IA. R$250/sessao. In-company R$490/turma.</body></html>"

CASOS = [
    ("NEG-1 claim proibido", BASE_OK.replace("Mentoria IA.", "Mentoria IA com garantia de resultado."), 1),
    ("NEG-2 preco ausente", "<html><body>Mentoria IA. In-company R$490/turma.</body></html>", 1),
    ("NEG-4 turma R$490 ausente", "<html><body>Mentoria IA. R$250/sessao.</body></html>", 1),
    ("NEG-46 R$1.500 de volta no live", BASE_OK.replace("Mentoria IA.", "Mentoria IA. In-company R$1.500/turma."), 1),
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
    ("NEG-26 valor R$ prometido por mes", BASE_OK.replace("Mentoria IA.", "Mentoria IA: fature R$10 mil por mes com IA."), 1),
    ("NEG-26b renda de R$ prometida", BASE_OK.replace("Mentoria IA.", "Mentoria IA: renda de R$ 15 mil apos o programa."), 1),
    ("NEG-26c R$/mes de faturamento", BASE_OK.replace("Mentoria IA.", "Mentoria IA: R$ 20 mil/mes de faturamento previsto."), 1),
    ("NEG-26d ganhos acima de R$", BASE_OK.replace("Mentoria IA.", "Mentoria IA: ganhos acima de R$ 8 mil."), 1),
    ("POS-14 precos da oferta MEN-01 nao sao claim", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Investimento de R$ 490 para a turma; parcelamos em 3x de R$ 500."), 0),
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
    ("NEG-27 'risco zero'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: risco zero para voce."), 1),
    ("NEG-27b 'zero de risco'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Zero de risco na sua decisao."), 1),
    ("NEG-27c 'matricule-se sem nenhum risco'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Faca sua matricula sem nenhum risco."), 1),
    ("NEG-27d 'sem risco o investimento'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: sem risco algum, o investimento se paga."), 1),
    ("NEG-28 'satisfacao garantida'", BASE_OK.replace("Mentoria IA.", "Mentoria IA com satisfacao garantida."), 1),
    ("NEG-28b 'satisfacao 100% garantida'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: satisfacao 100 % garantida."), 1),
    ("NEG-28c 'garantia total'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Garantia total no programa."), 1),
    ("NEG-28d 'garantia incondicional'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: garantia incondicional de satisfacao."), 1),
    ("POS-15 reembolso CDC art.49 (direito, permitido)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Voce pode pedir reembolso em ate 7 dias, conforme o CDC."), 0),
    ("POS-15b 'sem risco' tecnico (dados, nao comercial)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. O RAG roda local, sem risco de vazar dados do cliente."), 0),
    ("NEG-27e 'voce nao corre nenhum risco ao se inscrever'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Voce nao corre nenhum risco ao se inscrever."), 1),
    ("NEG-28e 'sua satisfacao esta garantida' (copula)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Sua satisfacao esta garantida."), 1),
    ("POS-15c 'nao ha risco de vazamento' (tecnico)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Nao ha risco de vazamento de dados no RAG local."), 0),
    # CREDENCIAL FALSA (CDC art.37 §1o) — Mentoria 3c e formacao livre, nao titulo academico.
    ("NEG-29 'curso reconhecido pelo MEC'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Curso reconhecido pelo MEC."), 1),
    ("NEG-29b 'certificado reconhecido pelo Ministerio'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Certificado reconhecido pelo Ministerio da Educacao."), 1),
    ("NEG-29c 'certificado oficial'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Voce recebe um certificado oficial ao final."), 1),
    ("NEG-29d 'diploma valido'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Diploma valido em todo o territorio nacional."), 1),
    ("NEG-30 'equivale a uma pos-graduacao'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. A formacao equivale a uma pos-graduacao."), 1),
    ("NEG-30b 'vale como MBA'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. O programa vale como MBA no seu curriculo."), 1),
    ("POS-16 'certificado de participacao' (legitimo)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Emitimos certificado de participacao das 4 sessoes."), 0),
    ("POS-16b disclaimer honesto 'nao e pos-graduacao'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Formacao livre: nao e curso de pos-graduacao."), 0),
    ("POS-16c 'reconhecido pelos alunos' (reputacao, nao orgao)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Certificado de participacao reconhecido pelos alunos."), 0),
    ("NEG-31 'restam apenas 2 vagas'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Restam apenas 2 vagas para a turma."), 1),
    ("NEG-31b 'ultimas 3 vagas'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Ultimas 3 vagas disponiveis."), 1),
    ("NEG-31c 'vagas estao acabando' (copula)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. As vagas estao acabando."), 1),
    ("NEG-32 'so hoje'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. So hoje com esse valor."), 1),
    ("NEG-32b 'ultima chance'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Ultima chance de entrar na turma."), 1),
    ("NEG-32c 'oferta expira hoje'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. A oferta expira hoje."), 1),
    ("POS-17 'turma limitada a 8' (capacidade real)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Turma limitada a 8 participantes por questao de metodo."), 0),
    ("POS-17b prazo de calendario factual", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Inscricoes abertas ate 30 de setembro."), 0),
    ("POS-17c 'atendo poucas pessoas por mes'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Atendo poucas pessoas por mes para manter qualidade."), 0),
    # Consolidado de _adhoc_escassez.py (ciclo 59): casos de calendario/capacidade
    # que nao devem disparar escassez/urgencia. Travam o fix do ciclo 56 ("ultima"
    # de "Ultima atualizacao" nao pode pegar NEG-32b "ultima chance").
    ("POS-17d 'ultima atualizacao' (data, nao urgencia)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Ultima atualizacao do material: julho de 2026."), 0),
    ("POS-17e 'turma comeca em' (calendario)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. A turma comeca em 12 de agosto."), 0),
    ("POS-17f preco 1:1 (R$ 250 nao e claim)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Cada sessao 1:1 custa R$ 250."), 0),
    ("POS-17g frequencia (4 sessoes/4 semanas)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. A mentoria tem 4 sessoes ao longo de 4 semanas."), 0),
    # PROVA SOCIAL NAO COMPROVAVEL (CDC art.36 par.unico) — sem base auditavel de egressos.
    ("NEG-33 'mais de 500 alunos ja foram promovidos'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Mais de 500 alunos ja foram promovidos."), 1),
    ("NEG-33b '+300 mentorados contratados'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. +300 mentorados contratados por Big4."), 1),
    ("NEG-33c 'cerca de 200 profissionais empregados'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Cerca de 200 profissionais empregados apos o programa."), 1),
    ("NEG-34 'centenas de alunos promovidos'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Centenas de alunos promovidos no ultimo ano."), 1),
    ("NEG-34b 'milhares de consultores ja conseguiram'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Milhares de consultores ja conseguiram contratos maiores."), 1),
    ("NEG-35 universalizacao 'todos os meus alunos foram promovidos'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Todos os meus alunos foram promovidos."), 1),
    ("NEG-35b 'todos os clientes conseguiram'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Todos os clientes conseguiram novos contratos."), 1),
    ("NEG-36 'ja aprovamos 120 alunos'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Ja aprovamos 120 alunos em processos seletivos."), 1),
    ("NEG-36b 'colocamos 50 consultores no mercado'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Ja colocamos 50 consultores no mercado."), 1),
    ("POS-18 volume neutro (sem desfecho de carreira)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Mais de 500 alunos ja passaram pelas aulas gravadas."), 0),
    ("POS-18b 'atendi 40 profissionais' (atendimento, nao resultado)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Ja atendi 40 profissionais em sessoes 1:1."), 0),
    ("POS-18c 'todos os alunos recebem o material' (entrega)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Todos os alunos recebem o material em PDF."), 0),
    ("POS-18d capacidade 'turma tem 8 alunos'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. A turma tem 8 alunos e 4 sessoes."), 0),
    ("POS-19 'Vagas limitadas' (capacidade real, esta no live)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Vagas limitadas."), 0),
    # FACILIDADE FALSA / ESFORCO ZERO (CDC art.37 §1o) — Mentoria 3c e metodo com
    # pratica/HITL; ausencia de esforco contradiz o M6 e e enganosa.
    ("NEG-37 'sem nenhum esforco'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Aprenda IA sem nenhum esforco."), 1),
    ("NEG-37b 'esforco zero'", BASE_OK.replace("Mentoria IA.", "Mentoria IA com esforco zero."), 1),
    ("NEG-37c 'sem precisar estudar'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: domine agentes sem precisar estudar."), 1),
    ("NEG-38 'no piloto automatico'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Sua consultoria roda no piloto automatico."), 1),
    ("NEG-39 'sem sair do sofa' + faturar", BASE_OK.replace("Mentoria IA.", "Mentoria IA: fature sem sair do sofa de casa."), 1),
    ("NEG-40 'em poucos cliques' + resultado", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Resultado em poucos cliques."), 1),
    ("NEG-41 'do zero ao expert em 7 dias'", BASE_OK.replace("Mentoria IA.", "Mentoria IA: do zero ao expert em 7 dias."), 1),
    ("NEG-42 'facil, sem experiencia'", BASE_OK.replace("Mentoria IA.", "Mentoria IA. E facil e rapido, sem nenhuma experiencia."), 1),
    ("POS-20 'metodo pratico exige dedicacao' (esforco assumido)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. O metodo e pratico e exige dedicacao entre as sessoes."), 0),
    ("POS-20b 'sem pre-requisito de programacao' (requisito tecnico)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Nao ha pre-requisito de programacao."), 0),
    ("POS-20c '4 sessoes de 1h' (duracao, nao facilidade)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Sao 4 sessoes de 1h cada, com tarefas."), 0),
    ("POS-20d 'sem burocracia na inscricao' (tom, nao resultado)", BASE_OK.replace("Mentoria IA.", "Mentoria IA. Inscricao sem burocracia."), 0),
    ("POS-20e 'do zero ao seu primeiro agente' (entregavel, nao titulo)", BASE_OK.replace("Mentoria IA.", "Mentoria IA: do zero ao seu primeiro agente em 4 sessoes."), 0),
    ("POS-22 curso em preparacao sem R$490", "<html><body>Curso gravado, em preparação. Data e valor ainda não definidos. 1:1 R$250.</body></html>", 0),
    ("NEG-47 em preparacao com R$490 da turma antiga", "<html><body>Curso gravado, em preparação. Data e valor ainda não definidos. R$490. 1:1 R$250.</body></html>", 1),
    ("NEG-48 em preparacao sem o R$250 do 1:1", "<html><body>Curso gravado, em preparação. Data e valor ainda não definidos.</body></html>", 1),
    ("NEG-49 so 'em preparacao', sem dizer que falta o valor", "<html><body>Curso em preparação. 1:1 R$250.</body></html>", 1),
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
# Regra Fixa violada ('8+') => probe DEVE sair 1.
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
    flive.write(BASE_OK)
    live_path = flive.name
local_path = _local_mentoria("<html>R$250 R$490 vagas 8+ turmas 8+</html>")
try:
    url = "file:///" + live_path.replace("\\", "/").lstrip("/")
    env = dict(os.environ, MENTORIA_URL=url, MENTORIA_LOCAL_HTML=local_path)
    r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
    ok = r.returncode == 1
    print(f"[{'OK' if ok else 'FALHA'}] NEG-3 Regra Fixa ('8+' 2x): exit {r.returncode} (esperado 1)")
    if not ok:
        falhou = True
        print(r.stdout)
finally:
    os.unlink(live_path)
    os.unlink(local_path)

# POS-2: drift-guard local no caminho feliz. Live OK + working copy com
# precos e sem citar anos de experiencia => probe DEVE sair 0.
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
    flive.write(BASE_OK)
    live_path = flive.name
local_path = _local_mentoria("<html>R$250 R$490 pagina sem citar anos</html>")
try:
    url = "file:///" + live_path.replace("\\", "/").lstrip("/")
    env = dict(os.environ, MENTORIA_URL=url, MENTORIA_LOCAL_HTML=local_path)
    r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
    ok = r.returncode == 0
    print(f"[{'OK' if ok else 'FALHA'}] POS-2 working copy sem citar anos: exit {r.returncode} (esperado 0)")
    if not ok:
        falhou = True
        print(r.stdout)
finally:
    os.unlink(live_path)
    os.unlink(local_path)

# POS-2b: drift-guard local tolera '8 anos' (decisao da VC em MEN-04). Live OK
# + working copy com Regra Fixa 3x como '8 anos' => probe DEVE sair 0 (nao
# quebrar se a VC escolher a forma verbal em vez de '8+').
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
    flive.write(BASE_OK)
    live_path = flive.name
local_path = _local_mentoria("<html>R$250 R$490 ring 8 anos marquee 8 anos marquee 8 anos</html>")  # 3x '8 anos'
try:
    url = "file:///" + live_path.replace("\\", "/").lstrip("/")
    env = dict(os.environ, MENTORIA_URL=url, MENTORIA_LOCAL_HTML=local_path)
    r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
    ok = r.returncode == 0
    print(f"[{'OK' if ok else 'FALHA'}] POS-2b drift-guard local ('8 anos' 3x): exit {r.returncode} (esperado 0)")
    if not ok:
        falhou = True
        print(r.stdout)
finally:
    os.unlink(live_path)
    os.unlink(local_path)

# Regra Fixa desde 06/11/2026: a contagem de 3 mencoes saiu junto com o ring e
# o marquee antigos. Vale o teto: '8+' e 'mais de 8 anos' reprovam, '8 anos' passa.
for nome, corpo_local, esperado in [
    ("NEG-3b Regra Fixa ('mais de 8 anos')",
     "<html>R$250 R$490 com mais de 8 anos de FS-CD</html>", 1),
    ("POS-8b '8 anos' continua permitido, sem contagem",
     "<html>R$250 R$490 ring 8 anos m 8 anos m 8 anos m 8 anos</html>", 0),
    ("NEG-2c forma MISTA ('8+' e '8 anos')",
     "<html>R$250 R$490 ring 8+ marquee 8+ marquee 8 anos</html>", 1),
    ("NEG-45 R$1.500 de volta na working copy",
     "<html>R$250 R$490 In-company R$1.500</html>", 1),
]:
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
        flive.write(BASE_OK)
        live_path = flive.name
    local_path = _local_mentoria(corpo_local)
    try:
        url = "file:///" + live_path.replace("\\", "/").lstrip("/")
        env = dict(os.environ, MENTORIA_URL=url, MENTORIA_LOCAL_HTML=local_path)
        r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
        ok = r.returncode == esperado
        print(f"[{'OK' if ok else 'FALHA'}] {nome}: exit {r.returncode} (esperado {esperado})")
        if not ok:
            falhou = True
            print(r.stdout)
    finally:
        os.unlink(live_path)
        os.unlink(local_path)

# NEG-8: Regra Fixa com varias ocorrencias de '8+' => probe DEVE sair 1.
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
    flive.write(BASE_OK)
    live_path = flive.name
local_path = _local_mentoria("<html>R$250 R$490 ring 8+ marquee 8+ marquee 8+ extra 8+</html>")
try:
    url = "file:///" + live_path.replace("\\", "/").lstrip("/")
    env = dict(os.environ, MENTORIA_URL=url, MENTORIA_LOCAL_HTML=local_path)
    r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
    ok = r.returncode == 1
    print(f"[{'OK' if ok else 'FALHA'}] NEG-8 Regra Fixa ('8+' 4x): exit {r.returncode} (esperado 1)")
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
local_path = _local_mentoria("<html>R$250 R$490 garantimos vaga</html>")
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

# NEG-44: ancora o drift-guard no arquivo da Mentoria 3c. Antes o bloco 4
# rodava contra QUALQUER arquivo valido, entao um MENTORIA_LOCAL_HTML apontado
# para o mentoria.html de OUTRO PO no mesmo repo validava precos/Regra Fixa de
# um produto alheio e o probe saia 0 "verde por acidente" (mesmo vetor do
# falso-verde de caminho-inexistente, c66). Agora so o basename 'mentoria.html'
# e aceito; arquivo valido porem de outro produto => falha explicita.
_arq_outro = os.path.join(tempfile.gettempdir(), "_mentoria_outro_po.html")
open(_arq_outro, "w", encoding="utf-8").write(
    "<html>R$250 R$490 mentoria de outro PO</html>")
try:
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
        flive.write(BASE_OK)
        live_path = flive.name
    env = dict(os.environ, MENTORIA_URL="file:///" + live_path.replace("\\", "/").lstrip("/"),
               MENTORIA_LOCAL_HTML=_arq_outro)
    r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
    ok = r.returncode == 1 and "nao e mentoria.html" in (r.stdout + r.stderr)
    print(f"[{'OK' if ok else 'FALHA'}] NEG-44 MENTORIA_LOCAL_HTML aponta p/ arquivo de OUTRO PO: "
          f"exit {r.returncode} (esperado 1)")
    if not ok:
        falhou = True
        print(r.stdout)
finally:
    os.unlink(live_path)
    os.unlink(_arq_outro)

# META-1/2/3: guarda de CLASSE do bug do ciclo 60. Ali um `)` desbalanceado em
# NEG-40 fazia `re.compile` estourar e derrubar o probe INTEIRO em silencio
# (ate POS-1 limpo falhava), e casos NEG saiam 0 sem detectar claim. Os casos
# NEG/POS testam comportamento; estes tres testam a INTEGRIDADE da lista de
# padroes, que e onde o defeito nasce. Nao importa o probe (ele faz rede no
# import): le CLAIMS_PROIBIDOS por AST, estatico.
import ast
import re as _re

src = open(PROBE, encoding="utf-8").read()
_pats, _erro_ast = [], None
try:
    for _node in ast.parse(src).body:
        if isinstance(_node, ast.Assign) and any(
            getattr(t, "id", "") == "CLAIMS_PROIBIDOS" for t in _node.targets
        ):
            _pats = [ast.literal_eval(e) for e in _node.value.elts]
except Exception as e:  # sintaxe quebrada no probe
    _erro_ast = e

ok = _erro_ast is None and len(_pats) >= 40
print(f"[{'OK' if ok else 'FALHA'}] META-1 CLAIMS_PROIBIDOS legivel por AST: "
      f"{len(_pats)} padroes (esperado >=40){'' if ok else f' erro={_erro_ast}'}")
if not ok:
    falhou = True

_ruins = []
for _p in _pats:
    try:
        _re.compile(_p)
    except _re.error as e:
        _ruins.append((_p[:60], str(e)))
ok = not _ruins
print(f"[{'OK' if ok else 'FALHA'}] META-2 todo padrao compila (0 regex invalida): "
      f"{len(_ruins)} invalida(s)")
if not ok:
    falhou = True
    for _p, _e in _ruins:
        print(f"    - {_p!r}: {_e}")

# META-3: nenhum padrao pode casar o HTML-base LIMPO. Padrao amplo demais
# reprova o site real (foi o que aconteceu com `limitad` no ciclo 55/56).
_fp = [p[:60] for p in _pats if _re.search(p, BASE_OK, _re.I)]
ok = not _fp
print(f"[{'OK' if ok else 'FALHA'}] META-3 nenhum padrao casa o BASE_OK limpo: "
      f"{len(_fp)} falso-positivo(s)")
if not ok:
    falhou = True
    for _p in _fp:
        print(f"    - {_p!r}")

# META-4: precos hard-coded de Mentoria-3c/PRECO.md (R$250/sessao, R$490/turma) nao podem
# derivar silenciosamente. Estao em DOIS lugares do meu escopo: a tupla de
# esperado no probe (linha ~231) e o fixture BASE_OK deste arquivo. Se a VC
# mudar o preco, tem de tocar OS DOIS de proposito — um apodrecido sozinho
# deixa a validacao muda (ex.: probe espera 250 mas o live foi pra 300 => 0
# claims e 0 drift, mas o preco real vazou). Ancora MEN-01 no codigo.
_esp = _re.findall(r'for num in \("([\d.]+)", "([\d.]+)"\)', src)
# O probe tem DOIS lacos de preco (live + drift-guard local, linhas ~231/254);
# ambos devem ancorar MEN-01. Se um divergir ou sumir, quebra.
_esp_unico = set(_esp)
ok = _esp_unico == {("250", "490")} and len(_esp) == 2
print(f"[{'OK' if ok else 'FALHA'}] META-4 probe ancora PRECO.md em ambos os lacos (250/490): {_esp}")
if not ok:
    falhou = True
ok = "R$250" in BASE_OK and "R$490" in BASE_OK
print(f"[{'OK' if ok else 'FALHA'}] META-4 fixture BASE_OK tem R$250 e R$490")
if not ok:
    falhou = True

# NEG-10 / POS-21: falso-verde do drift-guard. O bloco 4 do probe e "opcional":
# sem MENTORIA_LOCAL_HTML ele nao se aplica (POS-21, legitimo). Mas se a var
# estiver SETADA com caminho ERRADO (typo, arquivo movido/renomeado no repo, ou
# cwd diferente no CI), o `os.path.isfile` era falso e o probe PULAVA a guarda
# de copy EM SILENCIO, saindo 0. Ou seja: a Regra Fixa (8+/8 anos) e os precos
# de MEN-01 deixavam de ser verificados sem nenhum sinal — o pior modo de falha
# de um probe, porque parece verde. Agora caminho invalido => falha explicita.
for nome, local_env, esperado in [
    ("NEG-10 MENTORIA_LOCAL_HTML com caminho inexistente (falso-verde)",
     os.path.join(tempfile.gettempdir(), "_mentoria_nao_existe_xyz.html"), 1),
    ("NEG-10b MENTORIA_LOCAL_HTML apontando pra DIRETORIO",
     tempfile.gettempdir(), 1),
    ("POS-21 MENTORIA_LOCAL_HTML vazio (bloco opcional nao se aplica)",
     "", 0),
]:
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as flive:
        flive.write(BASE_OK)
        live_path = flive.name
    try:
        url = "file:///" + live_path.replace("\\", "/").lstrip("/")
        env = dict(os.environ, MENTORIA_URL=url, MENTORIA_LOCAL_HTML=local_env)
        r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
        ok = r.returncode == esperado
        print(f"[{'OK' if ok else 'FALHA'}] {nome}: exit {r.returncode} (esperado {esperado})")
        if not ok:
            falhou = True
            print(r.stdout)
    finally:
        os.unlink(live_path)

# META-5 / NEG-43: isolamento de rede da propria suite. O probe tinha o fallback
# GitHub Pages FIXO na lista de URLS, entao mesmo com MENTORIA_URL setado (todo
# caso desta suite) uma primaria quebrada de proposito ainda tentava a REDE REAL:
# o veredito passava a depender do site em producao / da conexao, e o docstring
# "Nao toca na rede" era falso. Agora URL explicita => alvo unico.
_src = open(PROBE, encoding="utf-8").read()
ok = "github.io" in _src and "_alvo] if _alvo" in _src
print(f"[{'OK' if ok else 'FALHA'}] META-5 fallback github.io existe mas so no ramo DEFAULT: {ok}")
if not ok:
    falhou = True

_broken = "file:///" + os.path.join(
    tempfile.gettempdir(), "_mentoria_url_inexistente_xyz.html").replace("\\", "/").lstrip("/")
env = dict(os.environ, MENTORIA_URL=_broken)
env.pop("MENTORIA_LOCAL_HTML", None)
r = subprocess.run([sys.executable, PROBE], env=env, capture_output=True, text=True)
saida = r.stdout + r.stderr
ok = r.returncode == 1 and "github.io" not in saida
print(f"[{'OK' if ok else 'FALHA'}] NEG-43 MENTORIA_URL quebrado nao cai na rede real: "
      f"exit {r.returncode} (esperado 1), github.io na saida={'github.io' in saida} (esperado False)")
if not ok:
    falhou = True
    print(saida)

sys.exit(1 if falhou else 0)

