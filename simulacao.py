# Quantos Painéis — dimensionamento de sistemas fotovoltaicos residenciais
# Copyright (C) 2026 Brenda Morel Bueno Ferreira
#
# Este programa é software livre: você pode redistribuí-lo e/ou modificá-lo
# nos termos da GNU Affero General Public License, versão 3 ou (a seu critério)
# qualquer versão posterior, publicada pela Free Software Foundation. Ele é
# distribuído SEM NENHUMA GARANTIA. O texto oficial, em inglês, vale sobre este
# resumo e está logo abaixo; a licença completa está no arquivo LICENSE do
# repositório.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""
simulacao.py - junta as pecas (calculo.py, geocoding.py e nasa_power.py)
numa unica funcao "simular", que recebe os dados que o usuario digita no
site (app.py) e devolve TODOS os resultados prontos, num unico pacote.

Os comentarios usam a numeracao de equacoes do desenvolvimento; a
correspondencia com o artigo esta no README.md. Varios comentarios
registram correcoes e numeros medidos durante o desenvolvimento (com a
data); os numeros oficiais sao os do artigo.
"""

import geocoding
import nasa_power
import sol_municipios
import rede_municipios
from geocoding import buscar_coordenadas, municipio_da_lista, ErroNominatim
from nasa_power import buscar_hsp_mensal, ErroNasaPower
from calculo import (
    hsp_medio_anual,
    hsp_medio_anual_simples,
    energia_diaria,
    consumo_alvo_dimensionamento,
    potencia_sistema_teorica,
    numero_paineis,
    potencia_instalada,
    geracao_estimada,
    tarifa_total,
    consumo_faturado_da_conta,
    valor_economizado_por_kwh,
    percentual_fio_b_vigente,
    ano_referencia_fio_b,
    fio_b_do_estado,
    fio_b_do_municipio,
    DATA_REFERENCIA_FIO_B,
    FONTE_FIO_B,
    energia_compensavel_anual,
    piso_disponibilidade,
    # NOTA T16: "piso_anual_efetivo" saiu desta lista porque deixou de ser
    # chamada DIRETAMENTE aqui. Ela continua viva e continua sendo a unica
    # definicao do piso do ano - agora e chamada por dentro de
    # consumo_alvo_dimensionamento() e de energia_compensavel_anual(), que
    # e justamente o que garante que o dimensionamento e a economia usem o
    # mesmo numero.
    economia_anual_estimada,
    faturas_mensais_com_creditos,
    payback_meses,
    payback_dentro_da_vida_util,
    VIDA_UTIL_MODULOS_ANOS,
    # Itens 28 e 11 (06/10/2026): o retorno passou a ser mes a mes, com a
    # escalada do Fio B e a degradacao dos modulos. payback_meses() continua
    # importado: a conta simples segue indo para a tela como referencia.
    retorno_mes_a_mes,
    DEGRADACAO_ANUAL_MODULOS,
    # Fase 4, N1 (03/11/2026): energia usada na hora (pergunta opcional).
    simultaneidade_do_perfil,
    economia_do_ano_com_simultaneidade,
    # Fase 4, N2 (04/11/2026): longo prazo (25 anos) - manutencao e troca do
    # inversor (premissas da EPE), pior caso da regra de 2029 e comparacao
    # com a poupanca.
    OEM_ANUAL_FRACAO,
    TROCA_INVERSOR_FRACAO,
    TROCA_INVERSOR_MES,
    FONTE_PREMISSAS_EPE,
    cobranca_maxima_pos_2029,
    tarifa_cheia_de_referencia,
    aviso_tarifa_da_conta,
    # Fase 4, item 31 (03/12/2026): ICMS na parte do uso da rede (TUSD) da
    # energia compensada.
    icms_tusd_da_simulacao,
    indicadores_longo_prazo,
    POUPANCA_REAL_ANUAL,
    POUPANCA_PERIODO,
    FONTE_POUPANCA,
    TESOURO_REAL_LIQUIDO_ANUAL,
    # NOTA T15: "potencia_inversor" e "potencia_inversor_comercial" deixaram
    # de ser chamadas DIRETAMENTE aqui. Elas continuam sendo a unica
    # definicao do encaixe na grade comercial (T4) - agora sao chamadas por
    # dentro de dimensionar_arranjo(), porque o numero de modulos pode subir
    # pelo minimo eletrico e isso muda o degrau do inversor. Ficam no import
    # porque o bloco de teste deste arquivo ainda pode querer usa-las.
    potencia_inversor,
    potencia_inversor_comercial,
    pnom_ratio,
    FABRICANTE_REFERENCIA_INVERSOR,
    # CORRECAO T15 (15/09/2026): a verificacao eletrica do arranjo. O
    # catalogo de modulos e inversores e as quatro verificacoes moram no
    # calculo.py pelo mesmo motivo da tabela do Fio B (T3a), da tabela do
    # piso de disponibilidade (T7) e do calendario (T17): sao dados de
    # fabricante e regras de projeto, e o motor e o unico lugar do sistema
    # que precisa conhece-los. O simulacao.py apenas consulta.
    CATALOGO_MODULOS,
    CATALOGO_INVERSORES,
    dimensionar_arranjo,
    # Fase 4, outras marcas (17/11/2026).
    MODULOS_DA_ESCOLHA_AUTOMATICA,
    PLACAS_DA_LISTA,
    dimensionar_arranjo_com_placa,
    dados_do_inversor,
    inversores_de_outras_marcas_que_servem,
    outras_marcas_para_a_tela,
    placa_serve_em_degrau_maior,
    TEMP_MINIMA_PROJETO_C,
    TEMP_MAXIMA_CELULA_C,
    EXCESSO_CORRENTE_ACEITAVEL,
    custo_sistema_greener,
    REFERENCIA_PRECOS,
    # CORRECAO T17 (14/09/2026): o calendario deixou de ser definido aqui
    # e passou a ser importado do motor. Manter uma copia local era o que
    # permitia que a Equacao 2 usasse 360 dias enquanto a Equacao 5 usava
    # 365 (Achado B). Agora ha um calendario so, em um lugar so.
    DIAS_NO_MES,
    NOMES_MESES,
    # Fase 4, item 7 (10/11/2026): acima deste porte o inversor e trifasico.
    LIMITE_MONOFASICO_KW,
    GRADE_INVERSORES_KW,
)

# Opcoes de painel - AGORA SO PARA REPRODUZIR CASO DE TESTE (T15/T12,
# 15/09/2026). O USUARIO NAO ESCOLHE MAIS O PAINEL.
#
# POR QUE A ESCOLHA SAIU DO FORMULARIO. A verificacao eletrica do T15
# mostrou que a escolha do painel nao era uma preferencia: era uma decisao
# tecnica que o leigo nao tem como avaliar, e em boa parte da faixa
# residencial ela nem existe. Os modulos de 550 e 670 Wp sao de celula
# 210 mm e puxam cerca de 17,5 A, contra os 13 A de entrada e 16 A de
# curto-circuito do inversor de corrente baixa - eles REPROVAM na
# verificacao de seguranca em qualquer porte, e so passam a ter par valido
# a partir de cerca de 450 kWh/mes, quando aparece inversor de corrente
# alta. Oferecer ao usuario uma opcao que a norma reprova e oferecer
# escolha falsa - o mesmo defeito que o T5 removeu do seletor de inversor.
#
# ALEM DISSO, medido no T12 (14/09/2026): escolher o painel nao muda a
# economia, so muda o desperdicio. O modelo de geracao e kWp x HSP x TD e
# e CEGO AO MODULO - dois sistemas de mesmo kWp dao o mesmo numero. O
# painel so entra pelo arredondamento para painel inteiro.
#
# ARGUMENTO QUE FECHOU A QUESTAO, e vale para o artigo: na vida real quem
# escolhe o modulo e a empresa integradora, conforme o estoque e a
# compatibilidade. Pedir essa escolha ao morador e pedir uma decisao que
# nao e dele.
#
# ESTE DICIONARIO CONTINUA EXISTINDO por um motivo so: os 5 casos de
# validacao do PVsyst precisam seguir reproduziveis. Passar opcao_painel
# na chamada forca aquele modulo, do mesmo jeito que passar
# percentual_fio_b ou piso_disponibilidade_kwh na mao reproduz os casos
# antigos. O formulario NAO envia mais este campo.
#
# ATENCAO (correcao T1, 12/09/2026): "preco_por_wp" NAO entra no custo do
# sistema desde o T1 - o custo vem da curva de preco da Greener, que
# depende do PORTE e nao da marca. Os precos ficam como memoria do modelo
# anterior, porque o artigo descreve a evolucao do motor.
PAINEIS = {
    "economico":     {"potencia_wp": 550, "preco_por_wp": 0.90,
                      "chave_catalogo": "trina_550"},
    "intermediario": {"potencia_wp": 600, "preco_por_wp": 1.20,
                      "chave_catalogo": "jinko_600"},
    "premium":       {"potencia_wp": 670, "preco_por_wp": 1.50,
                      "chave_catalogo": "trina_670"},
}

# O dicionario INVERSORES (preco por kW das tres faixas) foi REMOVIDO na
# correcao T1: com o custo vindo da curva Greener, o preco por kW do
# inversor deixou de ser usado. O parametro "opcao_inversor", que tinha
# ficado na assinatura de simular() so para nao quebrar chamadas antigas,
# foi REMOVIDO na correcao T5 (14/09/2026), junto com o seletor da tela.
# O mesmo vale para "percentual_bos": ele alimentava o modelo de custo
# antigo (equipamento + 35% de BOS) e ficou sem uso depois do T1.
# A POTENCIA do inversor continua sendo calculada normalmente (kWp x FDI)
# e encaixada na grade comercial - o que saiu foi a escolha de faixa de
# preco pedida ao usuario, que devolvia resultado identico nas tres.

# DIAS_NO_MES e NOMES_MESES vem do calculo.py desde o T17 - ver o import
# no topo do arquivo. A copia local que existia aqui foi removida.


# Como o nome do tipo de ligacao e escrito na TELA. A chave interna e sem
# acento de proposito (ela vem da tabela do motor e e comparada em codigo);
# o que o usuario le precisa ser portugues correto.
NOME_LIGACAO_NA_TELA = {
    "monofasica": "monofásica",
    "bifasica": "bifásica",
    "trifasica": "trifásica",
}


def _reais(valor):
    """Formata um numero no padrao brasileiro: 1.234,56 (ponto de milhar,
    virgula decimal). Feito com um passo intermediario porque trocar
    virgula por ponto direto na string corromperia a pontuacao do texto
    em volta - erro cometido e corrigido durante a implementacao do T18."""
    return f"{valor:,.2f}".replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def _numero(valor, casas=2):
    """Numero decimal no padrao brasileiro, sem separador de milhar."""
    return f"{valor:.{casas}f}".replace(".", ",")


# REVISAO DO SITE COM 2 AGENTES, I4 (04/12/2026): a mensagem do consumo baixo
# que nao se paga mostrava centavos ("R$ 5.796,80"). Agora usa o mesmo
# arredondamento do "Resumo rapido" (centena de reais, como o centenas() do
# resultado.html: meio para cima). So formatacao de texto: nenhuma conta muda.
def _inteiro(valor):
    """Inteiro com ponto de milhar: 5800 -> '5.800'."""
    return f"{int(valor):,d}".replace(",", ".")


def _centenas(valor):
    """Arredonda para a centena de reais (meio para cima), como o
    centenas() do resultado.html."""
    return _inteiro(int(valor / 100 + 0.5) * 100)


def _par_cerca(menor, maior):
    """Dois valores que a mensagem compara ('a economia somaria X, e o
    sistema custaria Y'): usa a centena; se a centena deixar os dois
    iguais, usa o real inteiro; se ainda ficarem iguais, os centavos.
    Assim o arredondamento nunca apaga a diferenca que a frase afirma."""
    for formato in (_centenas, lambda v: _inteiro(int(v + 0.5)), _reais):
        a, b = formato(menor), formato(maior)
        if a != b:
            return a, b
    return _reais(menor), _reais(maior)


# ---------------------------------------------------------------------
# Quando um servico de fora nao responde (passo 6, 01/10/2026)
# ---------------------------------------------------------------------
# A plataforma depende de dois servicos gratuitos: o Nominatim (OSM), que
# da a coordenada da cidade, e a NASA POWER, que da a irradiacao. Os dois
# tem cache (passos 1 e 2) e tentativas com espera (passo 4), mas podem
# falhar de vez: ai o geocoding.py levanta ErroNominatim e o nasa_power.py
# levanta ErroNasaPower.
#
# ATE AQUI essas excecoes subiam sem tratamento e quem estava no site via a
# pagina de erro do Flask ("Internal Server Error") - tela branca, sem
# explicacao, e com cara de defeito da plataforma. Agora elas viram o mesmo
# {"erro": ...} que o resto do arquivo ja devolve, com dois campos a mais
# para a tela: erro_servico_indisponivel (troca o titulo, porque nao e uma
# conclusao sobre o sistema, e sim uma indisponibilidade temporaria) e
# erro_detalhe_tecnico (linha discreta de auditoria - decisao da aluna,
# 01/10/2026).
#
# NAO HA PLANO B AQUI DE PROPOSITO. Sem coordenada e sem irradiacao da
# regiao, simular exigiria um valor de sol generico - e um resultado com
# cara de preciso e sem base na regiao da pessoa e pior que nenhum.
MENSAGEM_SEM_COORDENADA = (
    "A sua cidade foi reconhecida, mas não conseguimos obter agora as "
    "coordenadas geográficas dela, que vêm do OpenStreetMap. Isso não tem a "
    "ver com os dados que você informou.\n"
    "Espere alguns minutos e tente de novo — cidades já consultadas antes "
    "ficam guardadas aqui e respondem na hora."
)
MENSAGEM_SEM_IRRADIACAO = (
    "A sua cidade foi reconhecida, mas não conseguimos obter agora os dados "
    "de irradiação solar dela, que vêm do projeto POWER, da NASA. Em vez de "
    "usar um valor de sol genérico, que daria um resultado sem base na sua "
    "região, a plataforma preferiu não simular.\n"
    "Espere alguns minutos e tente de novo."
)


def _detalhe_tecnico(servico, tentativas, alternativa=None):
    """
    Monta a linha discreta de auditoria da tela de erro.

    Recebe o nome do servico e a lista de tentativas que o proprio modulo
    registrou (geocoding.ULTIMAS_TENTATIVAS, nasa_power.ULTIMO_DIAGNOSTICO).
    Essas listas guardam SO o que aconteceu na conversa com o servico
    ("HTTP 503", "sem resposta (Timeout)") - nenhum dado de quem simulou.

    A "alternativa" existe para UM caso real, achado ao provar isto em
    01/10/2026: depois de um aviso 429 ou 403, o geocoding.py fica 10
    minutos sem consultar e recusa na hora, sem registrar tentativa nenhuma
    - a lista vem vazia. Era justo o caso em que a pessoa mais precisa da
    informacao, porque a espera nao e de "alguns minutos". Nele usamos o
    texto da propria excecao, que diz quanto falta da pausa.

    Sem nada dos dois, devolve None e a tela nao mostra a linha.
    """
    passos = [str(t) for t in (tentativas or []) if str(t).strip()]
    if passos:
        return f"{servico}: " + "; ".join(passos)
    if alternativa and str(alternativa).strip():
        return f"{servico}: " + str(alternativa).strip()
    return None


def simular(cidade, consumo_medio_kwh, valor_fatura_reais,
            opcao_painel=None, placa=None, **outros):
    """
    Funcao principal: recebe os dados do usuario e devolve o resultado. A
    conta esta em _simular_com_ligacao() e _simular_uma_vez(), logo abaixo;
    os argumentos sao os mesmos (td, fdi, tipo_ligacao, consumo_por_mes_kwh
    etc. vao em "outros").

    FASE 4, OUTRAS MARCAS (17/11/2026). Depois da conta, dois campos novos,
    so no caminho de usuario (nao no de reproducao com opcao_painel):
      - "inversores_outras_marcas": inversores de outras marcas do mesmo
        degrau que passam nas quatro verificacoes com o mesmo numero de
        placas (ate 10 kW). A marca nao muda nenhum numero.
      - "outras_marcas_grupos" (2a rodada, 19/11/2026): o que a tela mostra
        em "Ver outros inversores que servem", em TODO resultado - um grupo
        ate 10 kW, um por rede acima (outras_marcas_para_a_tela).
      - "outras_placas": uma linha por placa de PLACAS_DA_LISTA. Cada linha
        e o resultado da SIMULACAO INTEIRA refeita com aquela placa (mesmos
        dados, placa=chave) - por isso os numeros da linha sao os mesmos da
        tela que o botao "Simular" abre. Custo medido: ~1 ms por simulacao
        com a tabela de sol (etapa 2, 12/11/2026).
    """
    resultado = _simular_com_ligacao(cidade, consumo_medio_kwh, valor_fatura_reais,
                                     opcao_painel=opcao_painel, placa=placa, **outros)
    if resultado.get("erro") or opcao_painel is not None:
        return resultado

    resultado["inversores_outras_marcas"] = [
        {"modelo": nome, "marca": dados_do_inversor(nome)["marca"],
         "registro_inmetro": dados_do_inversor(nome)["registro_inmetro"]}
        for nome, _laudo in inversores_de_outras_marcas_que_servem(
            resultado["numero_paineis"], resultado["modulo_chave"],
            resultado["potencia_inversor_kw"], exceto=resultado["inversor_modelo"])]

    resultado["outras_marcas_grupos"] = outras_marcas_para_a_tela(
        resultado["numero_paineis"], resultado["modulo_chave"],
        resultado["potencia_inversor_kw"], exceto=resultado["inversor_modelo"])

    linhas = []
    for chave in PLACAS_DA_LISTA:
        modulo = CATALOGO_MODULOS[chave]
        linha = {"chave": chave, "marca": modulo["nome"].split()[0],
                 "potencia_wp": modulo["potencia_wp"],
                 "bifacial": modulo.get("bifacial", False)}
        if chave == resultado["modulo_chave"]:
            outro = resultado
            linha["situacao"] = "atual"
        else:
            outro = _simular_com_ligacao(cidade, consumo_medio_kwh, valor_fatura_reais,
                                         placa=chave, **outros)
            if outro.get("motivo_inviabilidade") == "placa_nao_serve":
                linha["situacao"] = "nao_serve"
            elif outro.get("erro"):
                # Ex.: com esta placa o sistema nao se paga em 25 anos.
                linha["situacao"] = "sem_resultado"
                linha["motivo_inviabilidade"] = outro.get("motivo_inviabilidade")
            elif outro["inversor_de_outra_marca"]:
                linha["situacao"] = "outra_marca"
            else:
                linha["situacao"] = "aprovada"
        linha["numero_paineis"] = outro.get("numero_paineis")
        linha["potencia_instalada_kwp"] = outro.get("potencia_instalada_kwp")
        linha["potencia_inversor_kw"] = outro.get("potencia_inversor_kw")
        if linha["situacao"] in ("atual", "aprovada", "outra_marca"):
            linha["inversor_modelo"] = outro["inversor_modelo"]
            linha["inversor_marca"] = (dados_do_inversor(outro["inversor_modelo"]).get("marca")
                                       if outro["inversor_modelo"] else None)
            linha["custo_total_sistema"] = outro["custo_total_sistema"]
            linha["payback_meses"] = outro["payback_meses"]
            linha["economia_anual"] = outro["economia_anual"]
        if linha["situacao"] == "nao_serve":
            linha["motivo_tecnico"] = outro.get("motivo_tecnico")
            linha["serve_em_degrau_maior"] = (
                outro.get("potencia_inversor_kw") is not None
                and placa_serve_em_degrau_maior(chave, outro["potencia_inversor_kw"]))
        linhas.append(linha)
    resultado["outras_placas"] = linhas
    return resultado


def _simular_com_ligacao(cidade, consumo_medio_kwh, valor_fatura_reais,
            opcao_painel=None, placa=None,
            td=0.80, fdi=0.80, fio_b=None,
            percentual_fio_b=None,
            piso_disponibilidade_kwh=None,
            tipo_ligacao=None,
            consumo_por_mes_kwh=None, consumo_da_fatura_kwh=None,
            cobrancas_nao_energia_reais=None, distribuidora_cnpj=None,
            perfil_simultaneidade=None):
    """
    A conta de uma simulacao (simular() chama esta funcao; a conta inteira
    esta em _simular_uma_vez(), logo abaixo).

    LIGACAO TRIFASICA ACIMA DE 10 kW (fase 4, item 7, 10/11/2026). Acima de
    10 kW o inversor e trifasico, e a casa precisa de ligacao trifasica - e o
    minimo da conta da trifasica e de 100 kWh (art. 291 da REN ANEEL
    1.000/2021), e nao os 30 ou 50 kWh da mono e da bifasica. Por isso,
    quando a primeira conta pede mais de 10 kW e a ligacao usada nao e a
    trifasica, a conta e REFEITA com a ligacao trifasica (decisao da aluna,
    10/11/2026):
      - ligacao nao informada: presume-se a trifasica, e a tela avisa;
      - informada mono ou bifasica: o resultado sai mesmo assim, com o aviso
        de que a casa precisa trocar para a trifasica e de que o custo da
        troca nao esta na conta.
    Os campos "ligacao_original" e "ligacao_original_informada" guardam o
    que a pessoa tinha informado (ou o que foi presumido). Ate 10 kW nada
    muda: o resultado e o da primeira conta, sem tirar nem por.
    MEDIDO (passo 2, 10/11/2026): nas 1.149 simulacoes acima de 10 kW sem
    ligacao trifasica, a troca nao mudou painel nem retorno - nesse porte o
    Fio B cobrado ja passa do minimo da conta (art. 655-I).
    """
    argumentos = dict(
        cidade=cidade, consumo_medio_kwh=consumo_medio_kwh,
        valor_fatura_reais=valor_fatura_reais, opcao_painel=opcao_painel,
        placa=placa, td=td, fdi=fdi, fio_b=fio_b, percentual_fio_b=percentual_fio_b,
        piso_disponibilidade_kwh=piso_disponibilidade_kwh,
        tipo_ligacao=tipo_ligacao, consumo_por_mes_kwh=consumo_por_mes_kwh,
        consumo_da_fatura_kwh=consumo_da_fatura_kwh,
        cobrancas_nao_energia_reais=cobrancas_nao_energia_reais,
        distribuidora_cnpj=distribuidora_cnpj,
        perfil_simultaneidade=perfil_simultaneidade)
    resultado = _simular_uma_vez(**argumentos)

    ligacao_usada = resultado.get("tipo_ligacao")
    if ligacao_usada in (None, "trifasica") or not _precisa_de_trifasica(resultado, fdi):
        return resultado

    # A tarifa continua saindo da conta de HOJE, com o minimo da ligacao de
    # hoje (ver piso_da_conta_kwh em _simular_uma_vez). So o FUTURO - o
    # minimo da conta com os paineis - passa a ser o da trifasica.
    piso_de_hoje = piso_disponibilidade(tipo_ligacao)["piso_kwh"]
    refeito = _simular_uma_vez(**dict(argumentos, tipo_ligacao="trifasica",
                                      piso_da_conta_kwh=piso_de_hoje))
    refeito["ligacao_trocada_para_trifasica"] = True
    refeito["ligacao_original"] = ligacao_usada
    refeito["ligacao_original_informada"] = resultado.get("tipo_ligacao_informado", False)
    return refeito


def _precisa_de_trifasica(resultado, fdi):
    """
    True quando o sistema passa do porte monofasico (10 kW de inversor):
    com inversor indicado, pela potencia dele; sem arranjo (acima de 25 kW),
    pela potencia calculada do inversor (kWp x FDI).
    """
    if resultado.get("motivo_inviabilidade") == "sem_arranjo_valido":
        return resultado["potencia_instalada_kwp"] * fdi > LIMITE_MONOFASICO_KW + 1e-9
    if resultado.get("erro"):
        return False
    return resultado["potencia_inversor_kw"] > LIMITE_MONOFASICO_KW + 1e-9


def _simular_uma_vez(cidade, consumo_medio_kwh, valor_fatura_reais,
            opcao_painel=None, placa=None,
            td=0.80, fdi=0.80, fio_b=None,
            percentual_fio_b=None,
            piso_disponibilidade_kwh=None,
            tipo_ligacao=None,
            consumo_por_mes_kwh=None, consumo_da_fatura_kwh=None,
            cobrancas_nao_energia_reais=None, distribuidora_cnpj=None,
            perfil_simultaneidade=None, piso_da_conta_kwh=None):
    """
    piso_da_conta_kwh (fase 4, item 7, 10/11/2026): so simular() usa. Quando
    a conta e refeita com a ligacao trifasica, a conta de luz INFORMADA
    continua sendo da ligacao de hoje: se ela e de um mes abaixo do minimo,
    foi cobrada pelo minimo da ligacao de HOJE (30 ou 50 kWh), e e por ele
    que a tarifa (Equacao 2) tem de ser calculada. Em None, vale o minimo da
    propria conta (o de sempre).

    Funcao principal do protótipo: recebe os dados do usuario (o que vai
    vir do formulario do site) e devolve um dicionario com todos os
    resultados - numero de paineis, potencias, geracao mes a mes, economia
    e payback.

    cobrancas_nao_energia_reais (opcional, passo 6, 01/10/2026): quanto do
    valor da conta informada NAO e energia. Ver o bloco da Equacao 6 mais
    abaixo. Em branco (None ou 0), o calculo e exatamente o de antes.

    perfil_simultaneidade (opcional, fase 4, N1, 03/11/2026): em que horario a
    casa mais usa energia - "noite", "igual" ou "dia". Vira a fracao da
    geracao usada na hora (calculo.simultaneidade_do_perfil). Muda SO a
    economia, a fatura mes a mes e o retorno; o dimensionamento e o mesmo. Em
    branco ("nao sei"), o calculo e exatamente o de antes.
    """

    # 0) perfil de consumo do ano
    #
    # MODO MEDIA (padrao): a pessoa informa so o consumo medio mensal, e
    # o mesmo valor vale para os 12 meses. E o uso correto de uma media, e
    # e a decisao descrita na secao 3.3 do artigo.
    #
    # MODO MENSAL (opcional, 12/09/2026): a pessoa digita os 12 valores do
    # historico impresso na propria fatura. Nao e estimativa nem indice
    # regional - e o consumo real daquela casa. O dimensionamento continua
    # saindo do consumo do ano (mesma justificativa do HSP medio anual,
    # Equacao 1 do artigo); o que melhora e a fatura mes a mes e a tarifa.
    if consumo_por_mes_kwh:
        if not isinstance(consumo_por_mes_kwh, dict):
            consumo_por_mes_kwh = dict(zip(NOMES_MESES, consumo_por_mes_kwh))
        if len(consumo_por_mes_kwh) != 12:
            return {"erro": "Informe os 12 meses de consumo, ou deixe todos em branco "
                            "e use apenas o consumo médio."}
        modo_consumo = "mensal"
        # A media passa a ser derivada dos 12 valores, para nao existir
        # chance de o dimensionamento discordar do historico informado.
        consumo_medio_kwh = sum(consumo_por_mes_kwh.values()) / 12
    else:
        modo_consumo = "media"
        consumo_por_mes_kwh = {mes: consumo_medio_kwh for mes in NOMES_MESES}

    # 0b) TABELA DE SOL (B1, fase 4, 06/11/2026). Quando a cidade esta na
    # lista local e na tabela pre-calculada (sol_municipios.csv), o sol vem
    # dela e NINGUEM de fora e consultado: nem o OpenStreetMap (as
    # coordenadas so serviam para pedir o sol) nem a NASA POWER. A tabela
    # tem a MESMA grandeza que a NASA devolvia (ALLSKY_SFC_SW_DWN, 12 meses,
    # sem arredondar); o quadrado de 1 grau de cada municipio foi escolhido
    # pela regra da maioria entre 3 fontes de coordenada (ver o
    # montar_tabela_sol.py). Sem a tabela (arquivo faltando ou com defeito)
    # ou sem a cidade nela, o caminho antigo abaixo continua IDENTICO.
    identificado = municipio_da_lista(cidade)
    sol_da_tabela = (sol_municipios.sol_do_municipio(identificado["codigo_ibge"])
                     if identificado is not None else None)
    if sol_da_tabela is not None:
        coordenadas = identificado
        hsp_mensal = sol_da_tabela["hsp"]
        fonte_do_sol = "tabela"
    else:
        fonte_do_sol = "nasa_power"
        # 1) localizacao do usuario -> coordenadas (Passo 2)
        #
        # O try/except e do passo 6 (01/10/2026): sem ele, ErroNominatim subia
        # ate o Flask e a pessoa recebia a pagina de erro dele. Ver as
        # mensagens no comeco deste arquivo.
        try:
            coordenadas = buscar_coordenadas(cidade)
        except ErroNominatim as falha:
            return {"erro": MENSAGEM_SEM_COORDENADA,
                    "erro_servico_indisponivel": True,
                    "erro_detalhe_tecnico": _detalhe_tecnico(
                        "OpenStreetMap (Nominatim)", geocoding.ULTIMAS_TENTATIVAS,
                        alternativa=falha)}
        if coordenadas is None:
            # 01/10/2026 (passo 6): acentuacao corrigida (decisao da aluna). O
            # texto e o mesmo; so as palavras ficaram escritas certo.
            return {"erro": f"Não foi possível encontrar a cidade '{cidade}'."}

        # 2) coordenadas -> HSP mensal real (Passo 3)
        try:
            hsp_mensal = buscar_hsp_mensal(coordenadas["latitude"], coordenadas["longitude"])
        except ErroNasaPower:
            return {"erro": MENSAGEM_SEM_IRRADIACAO,
                    "erro_servico_indisponivel": True,
                    "erro_detalhe_tecnico": _detalhe_tecnico(
                        "NASA POWER",
                        (nasa_power.ULTIMO_DIAGNOSTICO or {}).get("tentativas"))}
    # CORRECAO T17 (14/09/2026), Achado C: a media anual passou a ser
    # ponderada pelos dias de cada mes, o mesmo peso que a Equacao 5 ja
    # aplicava na geracao. A media simples continua sendo calculada, mas
    # NAO alimenta nada - vai so para a tela e para o artigo poderem
    # mostrar de quanto foi a diferenca.
    hsp_medio = hsp_medio_anual(hsp_mensal)
    hsp_medio_simples = hsp_medio_anual_simples(hsp_mensal)

    # 2b) custo de disponibilidade e ALVO DE DIMENSIONAMENTO
    #
    # CORRECAO T16 (14/09/2026, Achado A da auditoria): este bloco SUBIU.
    # Ate aqui ele ficava la embaixo, no passo 5, junto com a economia -
    # porque o piso de disponibilidade so era usado para calcular dinheiro.
    # Agora ele tambem define o ALVO do dimensionamento, entao precisa ser
    # conhecido ANTES do passo 3. Nenhuma linha do bloco mudou de conteudo;
    # ele apenas mudou de lugar.
    #
    # CORRECAO T7 (14/09/2026): custo de disponibilidade, art. 291 da REN
    # ANEEL 1.000/2021. Ate aquele momento o piso valia 0, ou seja, a
    # plataforma assumia que os paineis podiam zerar a conta de luz - o que
    # nao acontece: a distribuidora fatura um minimo todo mes (30 kWh na
    # monofasica, 50 na bifasica, 100 na trifasica) mesmo de quem gera a
    # propria energia. Era o erro E4 da auditoria de 11/09/2026.
    #
    # O padrao do parametro mudou de 0.0 para None, seguindo o mesmo
    # desenho do percentual do Fio B no T3a: quando ninguem informa, o
    # valor vem da tabela do motor; quem informa na mao continua mandando,
    # e e assim que os 5 casos de validacao seguem reproduziveis.
    #
    # O impacto e DESIGUAL, e essa e a razao de o item ter entrado: como o
    # piso e fixo em kWh, ele pesa pouco em consumo alto (+10% de payback
    # a 550 kWh/mes) e muito em consumo baixo (+38% a 180 kWh/mes) - ou
    # seja, o erro era maior justamente no perfil em que a decisao de
    # instalar solar e mais delicada.
    if piso_disponibilidade_kwh is None:
        ligacao = piso_disponibilidade(tipo_ligacao)
        piso_disponibilidade_kwh = ligacao["piso_kwh"]
        tipo_ligacao_usado = ligacao["tipo_ligacao"]
        tipo_ligacao_informado = ligacao["tipo_informado"]
    else:
        # Piso informado na mao (reproducao de caso de teste): nao ha tipo
        # de ligacao a declarar, do mesmo jeito que o Fio B informado na
        # mao nao tem ano de referencia.
        tipo_ligacao_usado = None
        tipo_ligacao_informado = False

    # CORRECAO T20 (23/09/2026): a tarifa (Equacao 6), o Fio B e o valor
    # economizado por kWh (Equacao 7) SUBIRAM para antes do dimensionamento.
    # Motivo: pelo art. 655-I da REN ANEEL 1.000/2021, o custo de
    # disponibilidade e um minimo EM REAIS da conta, e o Fio B cobrado sobre
    # a energia compensada conta para atingi-lo. O quanto do consumo pode ser
    # compensado - e, portanto, o alvo do dimensionamento - passa a depender
    # da tarifa e do Fio B. Nenhum dos dois depende do tamanho do sistema,
    # entao podem ser calculados antes. Nenhuma linha deste bloco mudou de
    # conteudo; ele apenas mudou de lugar (o mesmo que o T16 fez com o piso).
    # Tarifa (Equacao 6): valor em R$ dividido pelo consumo em kWh DA MESMA
    # CONTA. Os dois vem da mesma folha de papel, entao a divisao e exata,
    # independente de qual mes seja.
    #
    # Ate 12/09/2026 o divisor era o consumo MEDIO ANUAL, enquanto o valor
    # em R$ vinha de uma conta especifica. O erro na tarifa era igual ao
    # quanto aquele mes fugia da media - e ia direto para a economia e o
    # payback. Quando o consumo da conta nao e informado, mantemos o
    # comportamento antigo para nao quebrar chamadas existentes.
    #
    # Limitacao declarada: a tarifa vem de UMA conta e carrega a bandeira
    # tarifaria daquele mes. O modelo adota essa tarifa para todo o periodo
    # de payback.
    consumo_de_referencia = consumo_medio_kwh
    if consumo_da_fatura_kwh and consumo_da_fatura_kwh > 0:
        consumo_de_referencia = consumo_da_fatura_kwh

    # CAMPO OPCIONAL DAS COBRANCAS QUE NAO SAO ENERGIA (passo 6, 01/10/2026;
    # decisao 3 do passo 5, ampliada pela aluna em 01/10 depois do achado da
    # taxa de lixo).
    #
    # O PROBLEMA: o formulario pede o "Valor total da conta (R$)" e a
    # Equacao 6 divide esse valor pelo consumo em kWh da mesma conta. Mas a
    # fatura de luz cobra, alem da energia, parcelas que NAO sao energia e
    # que os paineis NAO reduzem:
    #  - a contribuicao de iluminacao publica (CIP/COSIP), definida por lei
    #    MUNICIPAL e cobrada na fatura (art. 476 da REN ANEEL 1.000/2021).
    #    Ela aparece como item proprio, com a indicacao "municipal" ou
    #    "distrital" ao final da descricao (PRODIST, Modulo 11 - Anexo XI da
    #    REN ANEEL 956/2021, itens 30 e 30.1; o modelo de fatura residencial
    #    do item 68 do mesmo modulo mostra a linha "CONTRIBUICAO DE
    #    ILUMINACAO PUBLICA" somando no TOTAL A PAGAR);
    #  - a taxa ou tarifa de limpeza urbana e manejo de residuos solidos (a
    #    "taxa do lixo"), onde o municipio cobra junto com a luz - art. 343,
    #    § 2o, I da REN 1.000, na redacao da REN ANEEL 1.047/2022. O mesmo
    #    paragrafo e a prova de que as duas sao parcelas DISTINTAS do valor
    #    total: multa e juros por atraso nao incidem sobre elas;
    #  - multa, juros, atualizacao monetaria e parcelamentos (art. 343).
    #
    # Sem descontar, a tarifa sai maior do que a tarifa real de energia, e
    # uma tarifa maior infla a economia e encurta o payback - erro na
    # direcao OTIMISTA. Medido em 30/09/2026 com a Cosip real da faixa de
    # Manaus (R$ 47,91): payback de 38,0 para 33,5 meses, com os mesmos
    # paineis.
    #
    # NAO entram aqui (sao energia, e os paineis reduzem): a bandeira
    # tarifaria e os impostos (ICMS, PIS/Pasep, Cofins), que incidem sobre a
    # energia. Por isso a tela diz o que entra e o que nao entra.
    #
    # EM BRANCO O CALCULO E O DE ANTES, bit a bit: e o que mantem os 5 casos
    # de validacao do PVsyst reproduziveis.
    cobrancas = float(cobrancas_nao_energia_reais or 0.0)
    if cobrancas < 0:
        return {"erro": "O valor das cobranças que não são energia não pode "
                        "ser negativo."}
    if cobrancas >= valor_fatura_reais:
        return {"erro": (
            f"As cobranças que não são energia (R$ {_reais(cobrancas)}) somam o "
            f"valor total da conta (R$ {_reais(valor_fatura_reais)}), ou mais. "
            f"Sem a parte de energia não há tarifa para calcular. Confira os "
            f"dois valores na sua conta: o campo de cobranças deve receber "
            f"apenas as linhas que não são de energia, como a contribuição de "
            f"iluminação pública.")}

    valor_de_energia = valor_fatura_reais - cobrancas

    # CONTA DE UM MES ABAIXO DO MINIMO (revisao geral, parte 1, 07/10/2026;
    # decisao da aluna). Sem paineis, a distribuidora fatura o MAIOR entre o
    # consumo do mes e o custo de disponibilidade (art. 290, caput, e art. 291
    # da REN ANEEL 1.000/2021) - a mesma regra que faturas_mensais_com_creditos()
    # ja usa para a conta sem paineis. Num mes em que a casa consumiu menos
    # que o minimo (ferias, casa vazia), a conta cobra o minimo, e dividir o
    # valor pelo consumo daquele mes infla a tarifa (calculo.py,
    # consumo_faturado_da_conta): medido em Guaira,
    # bifasica, media de 300 kWh e conta de 20 kWh cobrada pelo minimo de
    # 50 kWh -> tarifa 2,5 vezes a real, 4 paineis em vez de 5 e retorno de
    # 1,4 ano em vez de 4,6. Por isso o divisor e o maior entre o consumo da
    # conta e o minimo da ligacao. Sem tipo de ligacao informado vale o minimo
    # da bifasica presumida (50 kWh): numa casa monofasica isso so pode deixar
    # a tarifa um pouco MENOR (lado conservador), e a tela avisa.
    # Acima do minimo (todos os 5 casos de validacao) nada muda, bit a bit.
    consumo_faturado_kwh = consumo_faturado_da_conta(
        consumo_de_referencia,
        piso_disponibilidade_kwh if piso_da_conta_kwh is None else piso_da_conta_kwh)
    tarifa_pelo_minimo = consumo_faturado_kwh > consumo_de_referencia
    tarifa = tarifa_total(valor_de_energia, consumo_faturado_kwh)

    # CORRECAO T3a (13/09/2026): o percentual do Fio B deixou de ser um
    # 0,60 fixo na assinatura desta funcao. Quando ninguem informa um
    # valor, ele vem da tabela da Lei 14.300/2022 pelo ano corrente
    # (calculo.py). Em 2026 o resultado e identico ao de antes - 60% -,
    # mas a partir de 01/01/2027 a plataforma se corrige sozinha.
    # Quem passar o percentual na mao continua mandando, e e assim que os
    # 5 casos de validacao seguem reproduziveis depois da virada do ano.
    if percentual_fio_b is None:
        ano_fio_b = ano_referencia_fio_b()
        percentual_fio_b = percentual_fio_b_vigente(ano_fio_b)
    else:
        ano_fio_b = None   # percentual informado na mao, sem ano de referencia

    # CORRECAO T19 (22/09/2026): o VALOR do Fio B em R$/kWh deixou de ser
    # um 0,20 fixo e sem fonte na assinatura desta funcao. Quando ninguem
    # informa, ele vem da tabela da ANEEL por estado (calculo.py), pelo
    # estado que a geocodificacao devolveu - o mesmo desenho do percentual
    # (T3a) e do piso (T7). Quem informa na mao continua mandando, e e
    # assim que os 5 casos de validacao antigos seguem reproduziveis.
    if fio_b is None:
        # PASSO 7 (02/10/2026): o Fio B passou a vir da distribuidora do
        # MUNICIPIO (codigo IBGE que a geocodificacao devolve), e nao mais da
        # capital do estado. A ordem de escolha - pessoa, unica, maior,
        # estado - e a regra de plano B estao no calculo.py. Quando os
        # arquivos de dados nao estao la, fio_b_do_municipio devolve
        # exatamente o que fio_b_do_estado devolvia, e nada muda.
        referencia_fio_b = fio_b_do_municipio(
            coordenadas.get("codigo_ibge"), coordenadas.get("uf"),
            cnpj_escolhido=distribuidora_cnpj)
        fio_b = referencia_fio_b["fio_b"]
    else:
        referencia_fio_b = {"fio_b": fio_b, "uf": None, "distribuidora": None,
                            "resolucao": None, "estado_identificado": False,
                            "vigencia_inicio_br": None, "vigencia_fim_br": None,
                            "vigencia_expirada": False, "origem": None,
                            "cnpj": None, "opcoes": [], "tabela_de_arquivo": False,
                            "informado_na_chamada": True}

    economia_kwh = valor_economizado_por_kwh(tarifa, fio_b, percentual_fio_b)

    # Parcela cobrada por kWh compensado (Fio B x percentual do ano), R$/kWh.
    parcela_fio_b_por_kwh = tarifa - economia_kwh

    # FASE 4, ITEM 31 (03/12/2026): ICMS NA PARTE DO USO DA REDE (TUSD) DA
    # ENERGIA COMPENSADA. Na maior parte do pais o ICMS so volta na parte de
    # energia (TE) do kWh compensado; na parte do uso da rede ele continua
    # cobrado (regra, excecoes e fontes no calculo.py, bloco "ICMS NA PARTE DO
    # USO DA REDE"). perda_icms_kwh = R$ que cada kWh compensado deixa de
    # devolver HOJE. Entra so no dinheiro (economia, conta mes a mes, retorno);
    # o dimensionamento e o teto do art. 655-I continuam com
    # parcela_fio_b_por_kwh, como antes. Fio B informado na chamada (casos de
    # validacao): nada muda.
    if referencia_fio_b.get("informado_na_chamada"):
        icms_tusd = None
        perda_icms_kwh = 0.0
    else:
        icms_tusd = icms_tusd_da_simulacao(referencia_fio_b, consumo_medio_kwh,
                                           tipo_ligacao_usado)
        perda_icms_kwh = tarifa * icms_tusd["perda"](ano_referencia_fio_b())

    consumo_anual_kwh = sum(consumo_por_mes_kwh.values())

    # O piso do ANO nao e sempre 12 x o piso mensal: num mes em que o
    # consumo fica abaixo do minimo, so o consumo daquele mes deixa de ser
    # compensado. Por isso o consumo mes a mes e passado adiante - e o que
    # mantem a Equacao 8a alinhada com o grafico da fatura (Equacao 8c) e,
    # desde o T16, tambem com o dimensionamento.
    alvo = consumo_alvo_dimensionamento(consumo_anual_kwh,
                                        piso_disponibilidade_kwh,
                                        consumo_por_mes_kwh,
                                        tarifa,
                                        parcela_fio_b_por_kwh)
    piso_anual_kwh = alvo["piso_anual_kwh"]
    consumo_compensavel_anual_kwh = alvo["consumo_compensavel_anual_kwh"]
    consumo_alvo_mensal_kwh = alvo["alvo_mensal_kwh"]

    # 2c) GUARDA DE VIABILIDADE, PARTE 1 (correcao T18, Achado E)
    #
    # Quando o consumo da casa nao passa do minimo que a distribuidora
    # fatura, nao existe energia a compensar. Antes desta guarda o motor
    # seguia em frente, chegava a economia zero e estourava numa divisao
    # por zero, derrubando o site com erro 500.
    #
    # A resposta certa nao e um erro de programa nem um numero: e dizer,
    # em portugues, que naquele perfil de consumo o sistema on-grid nao
    # se paga - e POR QUE. Isso e informacao util, e e exatamente o tipo
    # de resposta que uma ferramenta comercial de geracao de leads nao
    # daria.
    #
    # Os campos extras vao junto do erro para a tela poder, no futuro,
    # montar uma pagina propria em vez de uma caixa de aviso. Enquanto
    # essa tela nao existe, o app.py so exibe a mensagem.
    if consumo_compensavel_anual_kwh <= 0:
        piso_texto = f"{piso_disponibilidade_kwh:.0f}".replace(".", ",")
        nome_ligacao = NOME_LIGACAO_NA_TELA.get(tipo_ligacao_usado, tipo_ligacao_usado)
        ligacao_texto = (f"na ligação {nome_ligacao}"
                         if tipo_ligacao_informado else
                         "na ligação bifásica, que é o que consideramos quando "
                         "o tipo não é informado")
        return {
            # TEXTO EM BLOCO CORRIDO DE PROPOSITO: o resultado.html de hoje
            # nao preserva quebra de linha na caixa de aviso. Conferido no
            # navegador. Quando a tela ganhar um lugar proprio para este
            # caso (junto do T5 passo 4 e do T15), o texto pode voltar a ter
            # paragrafos.
            "erro": (
                f"Com um consumo de {consumo_medio_kwh:.0f} kWh por mês, um sistema "
                f"solar conectado à rede não se paga, e não é por erro nos dados que "
                f"você informou: a distribuidora cobra um mínimo de {piso_texto} kWh todo "
                f"mês ({ligacao_texto}), mesmo de quem tem painéis. É o custo de "
                f"disponibilidade, previsto no art. 291 da Resolução ANEEL "
                f"nº 1.000/2021, e ele paga a rede que continua à sua disposição. "
                f"Como o seu consumo não passa desse mínimo, não sobra nada para os "
                f"painéis abaterem: eles gerariam energia que viraria crédito e "
                f"expiraria sem nunca virar desconto. Se o consumo da casa aumentar, "
                f"ou se você souber que a ligação é de outro tipo, vale refazer a "
                f"simulação."
            ),
            "inviavel": True,
            "motivo_inviabilidade": "sem_energia_compensavel",
            "consumo_medio_mensal_kwh": consumo_medio_kwh,
            "piso_disponibilidade_kwh": piso_disponibilidade_kwh,
            "piso_anual_kwh": piso_anual_kwh,
            "tipo_ligacao": tipo_ligacao_usado,
            "tipo_ligacao_informado": tipo_ligacao_informado,
        }

    # 3) dimensionamento do sistema (Equacoes 3 e 4)
    #
    # CORRECAO T16 (14/09/2026): o que entra na Equacao 2 deixou de ser o
    # consumo medio CHEIO e passou a ser o alvo compensavel calculado
    # acima. A plataforma dimensionava para 300 kWh/mes e informava, na
    # mesma tela, que so 250 kWh podiam ser compensados - a diferenca era
    # painel comprado com retorno garantidamente zero. O raciocinio
    # completo esta em consumo_alvo_dimensionamento(), no calculo.py.
    # CORRECAO T17: quem entra na Equacao 2 e o consumo compensavel do
    # ANO, dividido pelos 365 dias do mesmo calendario da Equacao 5.
    # Antes era o valor mensal dividido por 30, o que dimensionava para um
    # ano de 360 dias e avaliava num ano de 365.
    e_diaria = energia_diaria(consumo_compensavel_anual_kwh)
    pot_teorica = potencia_sistema_teorica(e_diaria, hsp_medio, td)

    # CORRECAO T15 (15/09/2026), Achado D da auditoria: A PLATAFORMA PASSA
    # A ESCOLHER O MODULO, E A CONFERIR SE ELE CABE NO INVERSOR.
    #
    # Ate aqui este bloco pegava o painel que o usuario tinha escolhido no
    # formulario, calculava quantos cabiam e entregava. Nunca conferia se
    # aqueles modulos podiam ser ligados naquele inversor. Era meio
    # dimensionamento: a metade energetica estava certa e a metade
    # eletrica nao existia.
    #
    # O QUE ACONTECE AGORA, e e o que um projetista faz:
    #   1. calcula quantos modulos de CADA modelo do catalogo atendem a
    #      potencia teorica;
    #   2. fecha o arranjo de cada um - numero de strings, tensao a frio,
    #      tensao a quente, e o MINIMO ELETRICO de modulos;
    #   3. roda as quatro verificacoes contra os inversores daquele degrau,
    #      nas duas familias (corrente baixa e corrente alta);
    #   4. DESCARTA os pares reprovados;
    #   5. entre os aprovados, fica com o de MENOR CORRENTE (ver abaixo).
    #
    # CRITERIO DE ESCOLHA: MENOR CORRENTE PRIMEIRO. Entre os aprovados,
    # fica o modulo de corrente mais baixa - ordem fixa, que nao muda com
    # o consumo.
    #
    # POR QUE NAO E "MENOR PAYBACK". Medido no T12 (14/09/2026): rodando
    # os tres modulos de 100 a 900 kWh/mes, o vencedor troca 12 vezes em
    # 17 pontos, e em varios deles a vantagem e menor que 1% - duas
    # semanas em quatro anos. A razao e estrutural: o modelo de geracao e
    # kWp x HSP x TD e e CEGO AO MODULO, entao dois sistemas de mesmo kWp
    # dao o mesmo numero e o modulo so entra pelo arredondamento.
    # "Escolher o melhor painel pelo payback" e escolher qual
    # arredondamento desperdica menos.
    #
    # POR QUE TAMBEM NAO E "MENOR DESPERDICIO", que foi a primeira versao
    # desta funcao e chegou a ser implementada. Ela cai na MESMA armadilha,
    # e isso foi MEDIDO em 15/09/2026: o modulo escolhido troca 72 vezes
    # ao longo das tres ligacoes, de 10 a 1.480 kWh/mes. Duas pessoas com
    # 620 e 630 kWh/mes receberiam modulos diferentes E marcas diferentes
    # de inversor. Isso nao e recomendacao tecnica, e ruido: a diferenca
    # que produz a troca e menor que o erro do proprio modelo contra o
    # PVsyst (3,98% a 6,89%, secao 4.2 do artigo). E a mesma armadilha do
    # indice sazonal da EPE
    # (T11) e da faixa de preco com fontes comerciais (T6) - pareceria
    # mais preciso sem ser mais correto.
    #
    # POR QUE A CORRENTE E O CRITERIO CERTO. Ela e a grandeza que de fato
    # LIMITA a compatibilidade, e a unica que nao melhora com sistema
    # maior (numa string em serie a corrente do arranjo e a de um modulo
    # so). Margem contra o limite do inversor e seguranca de graca. E,
    # diferente do desperdicio, a ordem por corrente e ESTAVEL: e a mesma
    # em qualquer consumo e em qualquer cidade.
    #
    # CUSTO DESTA ESCOLHA, MEDIDO E DECLARADO: adotar a ordem fixa em vez
    # do menor desperdicio encarece +0,93% no custo somado de toda a faixa
    # residencial (419 pontos), e +7,21% no pior ponto individual
    # (540 kWh/mes monofasica: R$ 12.336,00 contra R$ 11.506,00, payback
    # de 3,20 contra 2,98 anos). Em troca, a resposta da plataforma para
    # de oscilar. Como 0,93% esta bem abaixo do erro do proprio modelo,
    # otimizar por ali seria dar ao numero uma autoridade que ele nao tem.
    #
    # RESULTADO QUE VALE PARA O ARTIGO: medido nos mesmos 419 pontos, o
    # modulo de 182 mm forma arranjo valido em 100% da faixa residencial,
    # e o de 210 mm so passa a ter par valido a partir de cerca de
    # 450 kWh/mes, quando aparece inversor de corrente alta. Ou seja: em
    # sistema residencial quem decide o modulo e a COMPATIBILIDADE
    # ELETRICA, nao o preco nem o payback. Isso responde "por que este
    # modulo?" na banca sem depender de criterio adotado.
    # FASE 4, OUTRAS MARCAS (17/11/2026): "placa" e a placa escolhida na
    # lista "Ver com outras placas" do resultado. NAO e o opcao_painel: aquele
    # e o caminho de reproducao dos casos do PVsyst e devolve o arranjo mesmo
    # reprovado; este procura um inversor de outra marca quando Growatt e Deye
    # nao servem, e, se nenhum servir, devolve a explicacao (nunca um arranjo
    # reprovado). A escolha automatica testa so as tres placas de sempre
    # (MODULOS_DA_ESCOLHA_AUTOMATICA): as placas novas ficam so na lista.
    if placa is not None:
        if opcao_painel is not None:
            raise ValueError("placa e opcao_painel nao podem vir juntos")
        chaves_a_testar = [placa]
        escolha_automatica = False
    elif opcao_painel is None:
        chaves_a_testar = list(MODULOS_DA_ESCOLHA_AUTOMATICA)
        escolha_automatica = True
    else:
        # Caminho de REPRODUCAO DE CASO DE TESTE, nao caminho de usuario.
        # O formulario nao envia mais este campo.
        chaves_a_testar = [PAINEIS[opcao_painel]["chave_catalogo"]]
        escolha_automatica = False

    arranjos = []
    for chave_modulo in chaves_a_testar:
        modulo_candidato = CATALOGO_MODULOS[chave_modulo]
        n_candidato = numero_paineis(pot_teorica, modulo_candidato["potencia_wp"])
        if placa is not None:
            arranjo_candidato = dimensionar_arranjo_com_placa(n_candidato, chave_modulo, fdi)
        else:
            arranjo_candidato = dimensionar_arranjo(n_candidato, chave_modulo, fdi)
        arranjo_candidato["desperdicio_kwp"] = (
            arranjo_candidato["potencia_instalada_kwp"] - pot_teorica)
        arranjos.append(arranjo_candidato)

    aprovados = [a for a in arranjos if a["aprovado"]]

    # Placa escolhida que nao serve neste porte (fase 4, outras marcas): a
    # resposta e a explicacao, nunca um arranjo reprovado. Pela tela isto
    # nao acontece - a linha dessa placa nao tem botao "Simular" -, mas o
    # pedido pode chegar montado a mao.
    if placa is not None and not aprovados:
        reprovado = arranjos[0]
        comercial = reprovado.get("inversor_comercial") or {}
        return {
            "erro": (f"Com o painel {CATALOGO_MODULOS[placa]['nome']}, não encontramos um "
                     f"inversor que funcione num sistema deste tamanho. Volte e escolha "
                     f"outro painel."),
            "inviavel": True,
            "motivo_inviabilidade": "placa_nao_serve",
            "motivo_tecnico": reprovado["motivo"],
            "placa_escolhida": placa,
            "numero_paineis": reprovado["numero_modulos"],
            "potencia_instalada_kwp": reprovado["potencia_instalada_kwp"],
            "potencia_inversor_kw": comercial.get("potencia_kw"),
            "consumo_medio_mensal_kwh": consumo_medio_kwh,
            "tipo_ligacao": tipo_ligacao_usado,
            "tipo_ligacao_informado": tipo_ligacao_informado,
        }

    # 3b) GUARDA DE VIABILIDADE, PARTE 3 (correcao T15)
    #
    # Nenhum modulo do catalogo forma arranjo valido neste porte. Na faixa
    # residencial isso so acontece acima de cerca de 1.450 kWh/mes, quando
    # o sistema passa de 12 kWp e a potencia do inversor sai da grade
    # monofasica - nao existe inversor monofasico com certificacao INMETRO
    # desse tamanho, e a partir dai o mercado passa para a linha
    # TRIFASICA, que exige ligacao trifasica na casa.
    #
    # ISTO SUBSTITUI, DE FORMA MELHOR, A PENDENCIA DO T4. O aviso de "fora
    # da grade" estava reservado desde 12/09 para a tela, e ate hoje a
    # plataforma imprimia a potencia calculada crua ("inversor de
    # 12,60 kW") no mesmo formato de sempre, como se fosse um produto que
    # existe para comprar. Agora a resposta e a explicacao, e nao um
    # numero que nao da para comprar.
    if escolha_automatica and not aprovados:
        pior = arranjos[0]
        # FASE 4, ITEM 7 (10/11/2026): com os degraus trifasicos ate 25 kW,
        # esta guarda so e alcancada ACIMA de 25 kW de inversor. O texto
        # antigo dizia "linha trifasica, em 380 V", o que estava errado para
        # as redes de 127/220 V, onde ha inversor trifasico de 220 V - e
        # agora a plataforma dimensiona esse porte. Texto curto, para o
        # leigo (pedido da aluna, 04/11).
        acima_do_teto = (pior["potencia_instalada_kwp"] * fdi
                         > GRADE_INVERSORES_KW[-1] + 1e-9)
        return {
            # Bloco corrido pelo mesmo motivo das guardas do T18: a caixa
            # de aviso do resultado.html nao preserva quebra de linha.
            "erro": (
                # (revisao geral, parte 3, 07/10/2026) consumo com ponto de milhar e, antes
                # da explicacao tecnica, a hipotese mais comum: numero digitado errado.
                f"Você informou um consumo de {f'{consumo_medio_kwh:,.0f}'.replace(',', '.')} kWh por mês. "
                f"Se o número foi digitado errado, volte e corrija. Se está certo: o sistema "
                f"precisaria de cerca de {_numero(pior['potencia_instalada_kwp'])} kWp"
                + (f", acima do maior inversor que esta simulação indica "
                   f"({_numero(GRADE_INVERSORES_KW[-1], 0)} kW). Um sistema desse tamanho já "
                   f"passa do porte residencial: a distribuidora costuma pedir um estudo da "
                   f"rede, e ele precisa de projeto feito por profissional habilitado."
                   if acima_do_teto else
                   f", e não encontramos um painel e um inversor de referência que funcionem "
                   f"juntos nesse porte. Um sistema assim precisa de projeto feito por "
                   f"profissional habilitado.")
            ),
            "inviavel": True,
            "motivo_inviabilidade": "sem_arranjo_valido",
            "motivo_tecnico": pior["motivo"],
            "consumo_medio_mensal_kwh": consumo_medio_kwh,
            "potencia_teorica_kwp": pot_teorica,
            "potencia_instalada_kwp": pior["potencia_instalada_kwp"],
            "numero_paineis": pior["numero_modulos"],
            "tipo_ligacao": tipo_ligacao_usado,
            "tipo_ligacao_informado": tipo_ligacao_informado,
        }

    if aprovados:
        arranjo = min(aprovados, key=lambda a: (
            CATALOGO_MODULOS[a["chave_modulo"]]["imp"],
            CATALOGO_MODULOS[a["chave_modulo"]]["formato_celula_mm"],
            CATALOGO_MODULOS[a["chave_modulo"]]["potencia_wp"],
        ))
    else:
        # Modulo FORCADO na chamada que reprovou na verificacao. Nao e
        # caminho de usuario: e reproducao de caso de teste. O resultado
        # sai mesmo assim, para o caso continuar reproduzivel, mas com
        # "arranjo_aprovado" False e o laudo junto. QUEM EXIBIR ISSO NA
        # TELA PRECISA LER ESSE CAMPO - e o Caso 5 do PVsyst (Trina de
        # 670 Wp num inversor de 2,0 kW) cai exatamente aqui.
        arranjo = arranjos[0]

    painel = CATALOGO_MODULOS[arranjo["chave_modulo"]]
    n_paineis = arranjo["numero_modulos"]
    pot_instalada = arranjo["potencia_instalada_kwp"]
    laudo_arranjo = arranjo["laudo"]

    # CORRECAO T4 (12/09/2026): a potencia calculada (kWp x FDI) e continua
    # e quase nunca existe para comprar - a plataforma chegava a indicar
    # "inversor de 2,14 kW". Agora ela e encaixada no menor degrau da grade
    # comercial que a atenda, sempre PARA CIMA ("antes sobrar do que
    # faltar"). Efeito colateral positivo: derruba o Pnom ratio e reduz o
    # clipping, aproximando a estimativa do PVsyst.
    # NOTA T15: o encaixe na grade agora acontece DENTRO de
    # dimensionar_arranjo(), porque o numero de modulos pode subir pelo
    # minimo eletrico e isso muda o degrau. A conta e a mesma do T4.
    inversor_comercial = arranjo["inversor_comercial"]
    pot_inversor_calculada = inversor_comercial["potencia_calculada_kw"]
    pot_inversor = inversor_comercial["potencia_kw"]
    razao_pnom = pnom_ratio(pot_instalada, pot_inversor)

    # 4) geracao mes a mes (Equacao 5)
    geracao_por_mes = {}
    for nome_mes, hsp_do_mes in zip(NOMES_MESES, hsp_mensal):
        dias = DIAS_NO_MES[nome_mes]
        geracao_por_mes[nome_mes] = geracao_estimada(pot_instalada, hsp_do_mes, td, dias)

    geracao_anual = sum(geracao_por_mes.values())
    geracao_media_mensal = geracao_anual / 12

    # 5) economia financeira (Equacoes 6, 7, 8a e 8b)
    #
    # CORRECAO T2 (12/09/2026): antes daqui saia
    #     economia_media_mensal = economia_mensal(geracao_media_mensal, economia_kwh)
    # ou seja, a geracao INTEIRA virava dinheiro, sem nenhum teto. Como o
    # numero de paineis e arredondado para cima, a geracao supera o consumo
    # (de +14,5% a +25,1% nos 5 casos de teste), e esse excedente estava
    # sendo contado como economia. No mundo real ele vira credito e expira
    # em 60 meses. Era o que produzia o resultado impossivel dos Casos 2 e 4:
    # economia mensal MAIOR que a fatura inteira.
    #
    # Agora a economia sai da energia COMPENSAVEL: min(geracao, consumo),
    # cortada no ANO e nunca no mes (ver comentario em energia_compensavel_anual).
    #
    # NOTA T16: "consumo_anual_kwh", o piso do ano e o alvo de
    # dimensionamento sao calculados agora no passo 2b, mais acima, porque
    # o dimensionamento passou a depender deles.
    # NOTA T20: a tarifa (Equacao 6) e o valor economizado por kWh (Equacao
    # 7) tambem subiram para o passo 2b, pelo mesmo motivo.

    energia_compensavel = energia_compensavel_anual(
        geracao_anual,
        consumo_anual_kwh,
        piso_disponibilidade_kwh,
        consumo_por_mes_kwh,
        tarifa,
        parcela_fio_b_por_kwh,
    )
    economia_anual = economia_anual_estimada(energia_compensavel,
                                             economia_kwh - perda_icms_kwh)

    # 5a) FASE 4, N1 (03/11/2026): ENERGIA USADA NA HORA. Quando a pessoa diz
    # em que horario a casa mais usa energia, uma fracao da geracao deixa de
    # ir para a rede: ela economiza a tarifa inteira, sem o Fio B, e reduz o
    # consumo puxado da rede (sobre o qual valem o minimo e o teto do art.
    # 655-I). As fracoes e as fontes estao em calculo.py, junto de
    # SIMULTANEIDADE_POR_PERFIL. Sem resposta, a fracao e 0 e este bloco nao
    # muda nada: economia e energia compensavel sao as de cima, bit a bit.
    simultaneidade = simultaneidade_do_perfil(perfil_simultaneidade)
    fracao_na_hora = simultaneidade["fracao"]
    energia_usada_na_hora_anual = 0.0
    if fracao_na_hora:
        conta_na_hora = economia_do_ano_com_simultaneidade(
            geracao_por_mes, consumo_por_mes_kwh, piso_disponibilidade_kwh,
            tarifa, parcela_fio_b_por_kwh, fracao_na_hora,
            perda_icms_por_kwh=perda_icms_kwh)
        economia_anual = conta_na_hora["economia"]
        energia_compensavel = conta_na_hora["compensada_kwh"]
        energia_usada_na_hora_anual = conta_na_hora["usada_na_hora_kwh"]
    economia_media_mensal = economia_anual / 12

    # Excedente estrutural de geracao: a parte que o sistema gera a mais do
    # que a casa consome no ano e que, por isso, NAO virou dinheiro no
    # calculo acima. Guardado para ser exibido na tela com honestidade.
    excedente_anual_kwh = max(geracao_anual - consumo_anual_kwh, 0.0)
    excedente_percentual = (
        (geracao_anual / consumo_anual_kwh - 1) * 100 if consumo_anual_kwh > 0 else 0.0
    )

    # 5b) CORRECAO T2b (12/09/2026): a fatura mes a mes passa a ser
    # calculada AQUI, no motor, e nao mais dentro do resultado.html.
    # Antes o template fazia a propria conta financeira e chegava a um
    # numero diferente do bloco de economia - a mesma pagina mostrava duas
    # economias para o mesmo sistema. Com a conta num lugar so, as duas
    # partes da tela leem o MESMO valor por construcao.
    serie_faturas = faturas_mensais_com_creditos(
        geracao_por_mes_kwh=geracao_por_mes,
        consumo_por_mes_kwh=consumo_por_mes_kwh,
        tarifa=tarifa,
        valor_economizado_kwh=economia_kwh,
        piso_disponibilidade_kwh=piso_disponibilidade_kwh,
        simultaneidade=fracao_na_hora,
        perda_icms_por_kwh=perda_icms_kwh,
    )
    fatura_por_mes = serie_faturas["fatura_por_mes"]
    fatura_sem_solar_por_mes = serie_faturas["fatura_sem_solar_por_mes"]
    fatura_media_com_solar = sum(fatura_por_mes.values()) / 12
    fatura_media_sem_solar = sum(fatura_sem_solar_por_mes.values()) / 12
    reducao_percentual_fatura = (
        (1 - fatura_media_com_solar / fatura_media_sem_solar) * 100
        if fatura_media_sem_solar > 0 else 0.0
    )

    # 6) custo do sistema e payback (Equacao 9)
    #
    # CORRECAO T1 (12/09/2026): antes daqui saia
    #     custo = (paineis + inversor) + 35% de BOS
    # O BOS de 35% era o maior erro do motor (E1): a Greener mede o servico
    # de instalacao entre 69% e 105% do equipamento nos portes residenciais.
    # O custo saia de 3% (5,4 kWp) a 31% (1,8 kWp) abaixo do mercado, com o
    # erro crescendo conforme o sistema encolhe.
    #
    # Agora o custo vem do preco de mercado do SISTEMA PRONTO, medido pela
    # Greener (setembro/2026, precos de junho/2026), interpolado pelo porte.
    # O parametro percentual_bos foi removido da assinatura no T5.
    custos = custo_sistema_greener(pot_instalada)
    custo_total = custos["custo_total"]
    payback_simples = payback_meses(custo_total, economia_media_mensal)

    # 6a) ITENS 28 E 11 (06/10/2026): o retorno que vale passou a ser o MES A
    # MES (calculo.retorno_mes_a_mes): a cobranca do Fio B sobe todo 1o de
    # janeiro ate 2029 (Lei 14.300/2022, art. 27) e os modulos perdem 0,5% ao
    # ano. A conta simples acima (custo / economia de um mes) supunha a
    # economia de hoje repetida para sempre e saia otimista - ate ~30% na
    # faixa residencial. Ela continua no resultado como "payback_simples_meses"
    # (e o numero do TCC). Quando o percentual foi informado na chamada, ele
    # vale para todos os meses. A economia_media_mensal continua sendo a de
    # HOJE (a do primeiro mes do fluxo, com o percentual do ano corrente).
    #
    # FASE 4, N2 (04/11/2026): o retorno passou a contar a MANUTENCAO (1% do
    # custo por ano) e a TROCA DO INVERSOR (15% do custo depois de 10 anos),
    # premissas da EPE (calculo.py, bloco "MANUTENCAO E TROCA DO INVERSOR"),
    # e a ser o mes a partir do qual a pessoa FICA no lucro. O mesmo fluxo vai
    # ate os 25 anos e da o "longo prazo" da tela. Uma segunda conta, igual
    # salvo pela cobranca de 2029 em diante (a maxima que a lei permite), da o
    # "pior caso" - so quando o percentual do Fio B segue a lei (nao nos casos
    # de validacao, que fixam o percentual).
    retorno = retorno_mes_a_mes(
        custo_total, geracao_anual, consumo_por_mes_kwh,
        piso_disponibilidade_kwh, tarifa, fio_b,
        percentual_fixo=None if ano_fio_b is not None else percentual_fio_b,
        simultaneidade=fracao_na_hora, geracao_por_mes_kwh=geracao_por_mes,
        oem_anual=OEM_ANUAL_FRACAO, troca_inversor=TROCA_INVERSOR_FRACAO,
        perda_icms=icms_tusd["perda"] if icms_tusd else None)
    payback = retorno["payback_meses"]
    longo_prazo = indicadores_longo_prazo(retorno, custo_total)
    cobranca_maxima, cobranca_maxima_estimada = (
        cobranca_maxima_pos_2029(referencia_fio_b) if ano_fio_b is not None
        else (None, None))
    if cobranca_maxima is not None:
        retorno_pior = retorno_mes_a_mes(
            custo_total, geracao_anual, consumo_por_mes_kwh,
            piso_disponibilidade_kwh, tarifa, fio_b,
            simultaneidade=fracao_na_hora, geracao_por_mes_kwh=geracao_por_mes,
            oem_anual=OEM_ANUAL_FRACAO, troca_inversor=TROCA_INVERSOR_FRACAO,
            cobranca_pos_2029=cobranca_maxima,
            perda_icms=icms_tusd["perda"] if icms_tusd else None)
        longo_prazo_pior = indicadores_longo_prazo(retorno_pior, custo_total)
        saldo_por_ano_pior = retorno_pior["anos_prazo"]
    else:
        longo_prazo_pior = None
        saldo_por_ano_pior = None

    # 6b) GUARDA DE VIABILIDADE, PARTE 2 (correcao T18, Achado E)
    #
    # Aqui ha energia a compensar, mas pouca. O sistema existe, tem custo
    # e tem economia - so que a economia e pequena demais para pagar o
    # investimento antes de os modulos acabarem. Antes desta guarda a
    # plataforma imprimia "128,8 anos" no mesmo formato de um payback
    # normal, sem nenhum aviso.
    #
    # DECISAO DE DESENHO A REGISTRAR: optou-se por NAO exibir a tabela de
    # resultados nesse caso, e sim a explicacao - mas com os numeros
    # dentro dela, para nao esconder nada de quem quiser conferir. O
    # criterio e a garantia de desempenho dos modulos (25 anos, Pinho e
    # Galdino, 2014), secao 3.3 do artigo.
    if not payback_dentro_da_vida_util(payback):
        # ITENS 28 E 11 (06/10/2026): o fluxo mes a mes so e somado dentro dos
        # 25 anos da garantia de desempenho (alem disso a degradacao e a regra
        # do Fio B deixam de ter fonte). Por isso a mensagem deixou de dizer
        # "levaria N anos" e passou a dizer quanto a economia soma em 25 anos,
        # contra o custo - o mesmo criterio, com um numero que a conta tem.
        acumulado_25 = retorno["acumulado_no_prazo"] or 0.0
        custos_25 = retorno["custos_prazo"]
        # "que diminui" so quando diminui mesmo: onde o minimo da conta prende
        # a economia (art. 655-I), a escalada do Fio B nao a muda.
        economia_cai = (retorno["anos"][-1]["economia_por_mes"]
                        < economia_media_mensal - 0.005)
        sistema = (f"A simulação indicaria {n_paineis} "
                   f"{'painel' if n_paineis == 1 else 'painéis'} "
                   f"({_numero(pot_instalada)} kWp) por cerca de R$ {_centenas(custo_total)}")
        if tarifa <= fio_b:
            # REVISAO GERAL, PARTE 1 (07/10/2026), achado 2: tarifa que nao
            # passa do proprio Fio B so acontece com conta digitada errada (ou
            # cobrancas quase iguais ao total). Ai a economia de cada kWh
            # compensado chega a zero ou fica NEGATIVA conforme o percentual
            # sobe, e a mensagem antiga escrevia "economia de cerca de R$ -15,51"
            # e punha a culpa no minimo da distribuidora (o piso do ano sai
            # maior que zero nesse caso por construcao de compensavel_do_mes,
            # achado A5 do revisor). Agora: sem numero de economia, e o motivo
            # verdadeiro - a tarifa calculada.
            mensagem = (
                f"Com um consumo de {consumo_medio_kwh:.0f} kWh por mês, um sistema "
                f"solar conectado à rede não chega a se pagar. {sistema}. Pela conta "
                f"que você informou, a tarifa é de R$ {_numero(tarifa)}/kWh, e a "
                f"parte do Fio B que continua sendo cobrada sobre a energia "
                f"compensada chega a R$ {_numero(fio_b)}/kWh (Lei nº 14.300/2022): "
                f"cada kWh compensado economizaria pouco ou nada. Uma tarifa tão "
                f"baixa é rara — confira se o valor e o consumo informados são da "
                f"mesma conta de luz e se o campo das cobranças que não são energia "
                f"não recebeu o valor da conta inteira.")
        else:
            # REVISAO DO SITE COM 2 AGENTES, I4 (04/12/2026), decisao da aluna:
            # sem centavos; no lugar de "sobra menos", a economia de 25 anos
            # contra o gasto de 25 anos (preco + manutencao + troca do
            # inversor), numa conta so; sem artigos de lei no meio (estao na
            # Metodologia); e, quando a ligacao nao foi informada, dizer qual
            # supusemos e sugerir informa-la - com 80 kWh, a monofasica se
            # paga nas cidades testadas (Curitiba, Guaira, Manaus, Campinas).
            if economia_media_mensal >= 0.5:
                economia_txt = _inteiro(int(economia_media_mensal + 0.5))
            else:
                economia_txt = _reais(economia_media_mensal)
            economia_25_txt, gasto_25_txt = _par_cerca(acumulado_25,
                                                       custo_total + custos_25)
            nome_ligacao_usada = NOME_LIGACAO_NA_TELA.get(tipo_ligacao_usado,
                                                          tipo_ligacao_usado)
            if tipo_ligacao_informado:
                frase_ligacao = (f" Na ligação {nome_ligacao_usada}, esse mínimo "
                                 f"equivale a {piso_disponibilidade_kwh:.0f} kWh.")
            else:
                frase_ligacao = (f" Consideramos ligação {nome_ligacao_usada}, com "
                                 f"mínimo de {piso_disponibilidade_kwh:.0f} kWh, porque "
                                 f"o tipo não foi informado.")
                piso_mono = piso_disponibilidade("monofasica")["piso_kwh"]
                if piso_mono < piso_disponibilidade_kwh:
                    frase_ligacao += (f" Se a sua for monofásica, o mínimo é de "
                                      f"{piso_mono:.0f} kWh e o resultado pode mudar: "
                                      f"informe a ligação no formulário e simule de novo.")
            mensagem = (
                f"Com um consumo de {consumo_medio_kwh:.0f} kWh por mês, um sistema "
                f"solar conectado à rede não chega a se pagar. {sistema}, com "
                f"economia de cerca de R$ {economia_txt} por mês hoje"
                + (", que diminui nos próximos anos" if economia_cai else "")
                + f". Em {VIDA_UTIL_MODULOS_ANOS} anos, que é a garantia de "
                f"desempenho dos próprios painéis, a economia somaria cerca de "
                f"R$ {economia_25_txt}, e o sistema custaria cerca de "
                f"R$ {gasto_25_txt} nesse tempo, contando a manutenção e uma "
                f"troca do inversor. "
                + (
                    # CORRECAO (auditoria de 23/09/2026): o motivo so e o
                    # custo de disponibilidade quando ele de fato limitou a
                    # compensacao (piso_anual_kwh > 0). Antes a mensagem
                    # culpava o minimo em qualquer caso.
                    f"O motivo é o valor mínimo que a distribuidora cobra todo "
                    f"mês de qualquer conta: com os painéis, a conta logo chega a "
                    f"esse mínimo e não desce mais, enquanto o custo de projeto e "
                    f"instalação quase não diminui." + frase_ligacao
                    if piso_anual_kwh > 0 else
                    f"O motivo é que cada kWh compensado economiza pouco: pela conta "
                    f"que você informou, a tarifa é de R$ {_numero(tarifa)}/kWh, e "
                    f"parte dela continua sendo cobrada sobre a energia compensada "
                    f"(o Fio B, Lei nº 14.300/2022). Confira se o valor e o consumo "
                    f"informados são da mesma conta de luz."
                ))
        return {
            # Bloco corrido pelo mesmo motivo da guarda anterior. Os numeros
            # vao DENTRO da mensagem de proposito: a plataforma nao mostra a
            # tabela nesse caso, mas tambem nao esconde nada de quem quiser
            # conferir a conta.
            "erro": mensagem,
            "inviavel": True,
            "motivo_inviabilidade": "payback_acima_da_vida_util",
            "consumo_medio_mensal_kwh": consumo_medio_kwh,
            "numero_paineis": n_paineis,
            "potencia_instalada_kwp": pot_instalada,
            "custo_total_sistema": custo_total,
            "economia_mensal_media": economia_media_mensal,
            "payback_meses": payback,
            "payback_simples_meses": payback_simples,
            "economia_25_anos": acumulado_25,
            "custos_25_anos": custos_25,
            "piso_disponibilidade_kwh": piso_disponibilidade_kwh,
            "tipo_ligacao": tipo_ligacao_usado,
            "tipo_ligacao_informado": tipo_ligacao_informado,
        }

    return {
        "cidade_encontrada": coordenadas["nome_encontrado"],
        # B1 (06/11/2026): de onde veio o sol - "tabela" (sol_municipios.csv)
        # ou "nasa_power" (caminho antigo). So auditoria; nada usa.
        "fonte_do_sol": fonte_do_sol,
        "sol_quadrado_nasa": sol_da_tabela["quadrado_nasa"] if sol_da_tabela else None,
        "sol_fontes_do_quadrado": sol_da_tabela["fontes_do_quadrado"] if sol_da_tabela else None,
        "sol_periodo": sol_municipios.periodo_da_tabela() if sol_da_tabela else None,
        # hsp_medio_anual passa a ser a media PONDERADA pelos dias do mes
        # (correcao T17). A media simples, que era o valor ate 14/09/2026,
        # vai junto para a tela e o artigo poderem comparar as duas.
        "hsp_medio_anual": hsp_medio,
        "hsp_medio_anual_simples": hsp_medio_simples,
        "hsp_por_mes": dict(zip(NOMES_MESES, hsp_mensal)),
        "numero_paineis": n_paineis,
        "potencia_instalada_kwp": pot_instalada,
        # potencia_inversor_kw passa a ser a COMERCIAL (correcao T4) - e a
        # que a tela mostra e a que deve ser replicada no PVsyst.
        "potencia_inversor_kw": pot_inversor,
        "potencia_inversor_calculada_kw": pot_inversor_calculada,
        "inversor_fora_da_grade": inversor_comercial["fora_da_grade"],
        "fabricante_referencia_inversor": FABRICANTE_REFERENCIA_INVERSOR,
        "pnom_ratio": razao_pnom,
        # --- campos novos da correcao T15 (verificacao eletrica) --------
        # O MODULO. A plataforma passou a escolher, entao ela precisa
        # DIZER qual escolheu e de onde veio o dado - um numero de
        # datasheet sem a folha citada nao se defende em banca.
        "modulo_modelo": painel["nome"],
        "modulo_fabricante": painel["fabricante"],
        "modulo_potencia_wp": painel["potencia_wp"],
        "modulo_formato_celula_mm": painel["formato_celula_mm"],
        "modulo_fonte_datasheet": painel["fonte"],
        "modulo_escolhido_pela_plataforma": escolha_automatica,
        # Fase 4, outras marcas (17/11/2026).
        "modulo_chave": arranjo["chave_modulo"],
        "modulo_bifacial": painel.get("bifacial", False),
        "modulo_celula_retangular": painel.get("celula_retangular", False),
        "placa_escolhida": placa,
        "inversor_de_outra_marca": arranjo.get("inversor_de_outra_marca", False),
        # Modelos que a plataforma testou e DESCARTOU, com o motivo. Existe
        # para a tela poder responder "por que este modulo e nao aquele" -
        # que e a diferenca entre uma ferramenta que decide e uma que
        # manda obedecer.
        "modulos_descartados": [
            {
                "modelo": CATALOGO_MODULOS[a["chave_modulo"]]["nome"],
                "potencia_wp": CATALOGO_MODULOS[a["chave_modulo"]]["potencia_wp"],
                "formato_celula_mm": CATALOGO_MODULOS[a["chave_modulo"]]["formato_celula_mm"],
                "motivo": a["motivo"],
            }
            for a in arranjos if not a["aprovado"]
        ],
        # O INVERSOR, agora com modelo e nao so potencia.
        "inversor_modelo": arranjo["inversor"],
        "inversor_familia": (dados_do_inversor(arranjo["inversor"])["familia"]
                             if arranjo["inversor"] else None),
        "inversor_classe_corrente": (
            dados_do_inversor(arranjo["inversor"])["classe_corrente"]
            if arranjo["inversor"] else None),
        # FASE 4, ITEM 7 (10/11/2026): acima de 10 kW o inversor e
        # trifasico, e o degrau tem um modelo por tensao de rede (127/220 V e
        # 220/380 V). "inversor_modelo" acima e o de 127/220 V; os dois vem
        # aqui, cada um com o seu laudo (a divisao em strings pode ser
        # diferente de um para o outro). None ate 10 kW.
        "inversor_trifasico": pot_inversor > LIMITE_MONOFASICO_KW + 1e-9,
        "inversores_por_tensao": arranjo.get("inversores_por_tensao"),
        # FASE 4, REDE POR CIDADE (11/11/2026): rede trifasica mais comum no
        # municipio ("127/220" ou "220/380"; tabela rede_municipios.csv, da
        # BDGD da ANEEL). So muda a ORDEM dos dois modelos acima e uma frase
        # na tela; nao entra em nenhuma conta. None ate 10 kW, quando a cidade
        # tem as duas redes, sem dado ou com a tabela desligada.
        "rede_da_cidade": (rede_municipios.rede_do_municipio(coordenadas.get("codigo_ibge"))
                           if arranjo.get("inversores_por_tensao") else None),
        # Preenchidos por simular() quando a conta foi refeita com a ligacao
        # trifasica (ver a docstring de simular).
        "ligacao_trocada_para_trifasica": False,
        "ligacao_original": None,
        "ligacao_original_informada": None,
        # O ARRANJO. E isto que faltava: a plataforma dizia "5 paineis" e
        # nao dizia COMO eles se ligam.
        "arranjo_aprovado": arranjo["aprovado"],
        "arranjo_strings": laudo_arranjo["strings"] if laudo_arranjo else None,
        "arranjo_modulos_por_string": (laudo_arranjo["modulos_por_string"]
                                       if laudo_arranjo else None),
        "arranjo_tensao_maxima_a_frio_v": (laudo_arranjo["tensao_maxima_a_frio_v"]
                                           if laudo_arranjo else None),
        "arranjo_tensao_mpp_a_quente_v": (laudo_arranjo["tensao_mpp_a_quente_v"]
                                          if laudo_arranjo else None),
        "arranjo_tensao_mpp_a_frio_v": (laudo_arranjo["tensao_mpp_a_frio_v"]
                                        if laudo_arranjo else None),
        "arranjo_excesso_corrente": (laudo_arranjo["excesso_corrente"]
                                     if laudo_arranjo else None),
        "arranjo_laudo": laudo_arranjo,
        "arranjo_motivo_reprovacao": arranjo["motivo"],
        # MINIMO ELETRICO: True quando o arranjo teve de crescer porque um
        # modulo so nao alcanca o piso da janela de MPPT do inversor. A
        # tela PRECISA declarar isso, porque nesses casos o sistema ficou
        # maior do que o consumo justifica - e esconder isso repetiria o
        # erro que o T16 corrigiu.
        "arranjo_subiu_pelo_minimo_eletrico": arranjo["subiu_pelo_minimo_eletrico"],
        "numero_paineis_por_energia": arranjo["numero_modulos_por_energia"],
        "potencia_teorica_kwp": pot_teorica,
        "desperdicio_kwp": arranjo["desperdicio_kwp"],
        # Premissas declaradas da verificacao, para a tela e o artigo nao
        # precisarem repetir numero na mao.
        "temperatura_minima_projeto_c": TEMP_MINIMA_PROJETO_C,
        "temperatura_maxima_celula_c": TEMP_MAXIMA_CELULA_C,
        "excesso_corrente_aceitavel": EXCESSO_CORRENTE_ACEITAVEL,
        "geracao_por_mes_kwh": geracao_por_mes,
        "geracao_anual_kwh": geracao_anual,
        # --- novos campos da correcao T2 (nenhum campo antigo foi removido) ---
        "consumo_anual_kwh": consumo_anual_kwh,
        "energia_compensavel_anual_kwh": energia_compensavel,
        "excedente_anual_kwh": excedente_anual_kwh,
        "excedente_percentual": excedente_percentual,
        "valor_economizado_por_kwh": economia_kwh,
        # --- fase 4, item 31 (03/12/2026): ICMS na parte do uso da rede ---
        # icms_tusd_regra None = Fio B informado na chamada (nada aplicado).
        # "so_te" (regra do pais), "lei_mg" ou "justica" (MT, GO). (O ES saiu
        # das excecoes em 03/12/2026: so o programa GERAR isenta.)
        # icms_tusd_perda_por_kwh: R$ que cada kWh compensado deixa de
        # devolver hoje (ja descontado da economia, da conta e do retorno).
        "icms_tusd_regra": icms_tusd["regra"] if icms_tusd else None,
        "icms_tusd_uf": icms_tusd["uf"] if icms_tusd else None,
        "icms_tusd_aliquota": icms_tusd["aliquota_hoje"] if icms_tusd else None,
        "icms_tusd_parte_tusd": icms_tusd["parte_tusd"] if icms_tusd else None,
        "icms_tusd_origem_parte": icms_tusd["origem_parte_tusd"] if icms_tusd else None,
        "icms_tusd_fonte": icms_tusd["fonte"] if icms_tusd else None,
        "icms_tusd_perda_por_kwh": perda_icms_kwh,
        # --- fase 4, N1 (03/11/2026): energia usada na hora ---
        # simultaneidade_informada False = a pessoa nao respondeu e a conta e
        # a de 0% (a de antes); a tela diz isso. Com resposta,
        # energia_compensavel_anual_kwh passa a ser so a parte que vai e volta
        # pela rede, e energia_usada_na_hora_anual_kwh a parte usada na hora.
        "simultaneidade_perfil": simultaneidade["perfil"],
        "simultaneidade_fracao": fracao_na_hora,
        "simultaneidade_informada": simultaneidade["informado"],
        "energia_usada_na_hora_anual_kwh": energia_usada_na_hora_anual,
        # --- novos campos da correcao T3a (Fio B pelo ano corrente) ---
        # ano_referencia_fio_b vem None quando o percentual foi informado
        # na chamada; a tela so deve exibir o ano quando ele existir.
        "percentual_fio_b": percentual_fio_b,
        "valor_fio_b_por_kwh": fio_b,
        # --- novos campos da correcao T19 (Fio B por estado) ---
        # fio_b_estado_identificado False significa que a tela PRECISA
        # declarar que foi usada a mediana nacional, e nao o valor do
        # estado da pessoa.
        "fio_b_uf": referencia_fio_b["uf"],
        "fio_b_distribuidora_referencia": referencia_fio_b["distribuidora"],
        "fio_b_resolucao": referencia_fio_b["resolucao"],
        "fio_b_estado_identificado": referencia_fio_b["estado_identificado"],
        "fio_b_informado_na_chamada": referencia_fio_b.get("informado_na_chamada", False),
        "fio_b_data_referencia": DATA_REFERENCIA_FIO_B,
        "fio_b_fonte": FONTE_FIO_B,
        # --- novos campos de 01/10/2026 (passo 6): vigencia da tarifa ---
        # A tela passa a dizer ATE QUANDO o Fio B usado vale, em vez de
        # so a data em que a tabela foi montada. fio_b_vigencia_expirada
        # True significa que a tela PRECISA avisar que o valor pode estar
        # desatualizado (cada distribuidora reajusta uma vez por ano, em
        # data propria) e que a economia mostrada tende a ficar otimista.
        "fio_b_vigencia_inicio": referencia_fio_b.get("vigencia_inicio_br"),
        "fio_b_vigencia_fim": referencia_fio_b.get("vigencia_fim_br"),
        "fio_b_vigencia_expirada": referencia_fio_b.get("vigencia_expirada", False),
        # --- novos campos do passo 7 (02/10/2026): qual distribuidora entrou
        # na conta e POR QUE. fio_b_origem diz de onde veio a escolha:
        # "informada" (a pessoa disse), "unica" (so uma atende o municipio),
        # "maior" (mais de uma e a pessoa nao sabe: usamos a de maior Fio B,
        # que da a MENOR economia) ou "estado" (plano B, criterio da capital).
        "fio_b_origem": referencia_fio_b.get("origem"),
        "fio_b_cnpj": referencia_fio_b.get("cnpj"),
        "fio_b_opcoes_do_municipio": referencia_fio_b.get("opcoes") or [],
        "fio_b_tabela_de_arquivo": referencia_fio_b.get("tabela_de_arquivo", False),
        # FASE 4, item 9 opcao B (01/12/2026): so para o aviso de conta fora do
        # comum (nenhuma conta usa). None = a tela usa o aviso nacional.
        "tarifa_cheia_referencia": tarifa_cheia_de_referencia(referencia_fio_b),
        "aviso_tarifa_conta": aviso_tarifa_da_conta(
            tarifa, tarifa_cheia_de_referencia(referencia_fio_b)),
        "ano_referencia_fio_b": ano_fio_b,
        # --- novos campos da correcao T7 (custo de disponibilidade) ---
        # tipo_ligacao vem None quando o piso foi informado na mao.
        # tipo_ligacao_informado False significa que a tela PRECISA
        # declarar que a bifasica foi uma premissa, e nao um dado.
        "tipo_ligacao": tipo_ligacao_usado,
        "tipo_ligacao_informado": tipo_ligacao_informado,
        "piso_disponibilidade_kwh": piso_disponibilidade_kwh,
        "piso_anual_kwh": piso_anual_kwh,
        # --- novos campos da correcao T16 (alvo do dimensionamento) ---
        # CUIDADO PARA NAO CONFUNDIR COM "energia_compensavel_anual_kwh",
        # que esta mais acima e e OUTRA grandeza:
        #   consumo_compensavel_anual_kwh = teto de DEMANDA
        #       (consumo do ano - piso do ano). Nao depende do sistema.
        #       E o alvo do dimensionamento.
        #   energia_compensavel_anual_kwh = o que de fato sera abatido
        #       (o menor entre a geracao e o teto acima). Depende do
        #       sistema que foi dimensionado.
        # Quando o sistema esta bem dimensionado os dois numeros coincidem
        # ou ficam muito proximos. Ficam para a tela e para o artigo
        # poderem mostrar POR QUE o sistema tem o tamanho que tem.
        "consumo_compensavel_anual_kwh": consumo_compensavel_anual_kwh,
        "consumo_alvo_dimensionamento_kwh": consumo_alvo_mensal_kwh,
        # --- novos campos da correcao T2b (grafico da fatura mes a mes) ---
        "fatura_informada": valor_fatura_reais,
        # --- novos campos do passo 6 (01/10/2026): cobrancas que nao sao
        # energia. cobrancas_nao_energia vem 0.0 quando a pessoa deixou o
        # campo em branco, e aí valor_de_energia e igual a fatura informada
        # e a tela nao mostra nada a mais.
        "cobrancas_nao_energia_reais": cobrancas,
        "valor_de_energia_reais": valor_de_energia,
        "modo_consumo": modo_consumo,
        "consumo_da_fatura_kwh": consumo_de_referencia,
        # Revisao geral, parte 1 (07/10/2026): True quando o consumo da conta
        # ficou abaixo do minimo da ligacao e a tarifa saiu do minimo (ver o
        # bloco da Equacao 6). A tela PRECISA avisar.
        "tarifa_pelo_minimo": tarifa_pelo_minimo,
        # Fase 4, item 7: o minimo pelo qual a conta informada foi cobrada
        # (o da ligacao de hoje, mesmo quando a conta foi refeita com a
        # trifasica). Igual ao piso_disponibilidade_kwh nos demais casos.
        "piso_da_conta_kwh": (piso_disponibilidade_kwh if piso_da_conta_kwh is None
                              else piso_da_conta_kwh),
        "consumo_faturado_kwh": consumo_faturado_kwh,
        "consumo_medio_mensal_kwh": consumo_medio_kwh,
        "consumo_por_mes_kwh": consumo_por_mes_kwh,
        "fatura_por_mes_reais": fatura_por_mes,
        "fatura_sem_solar_por_mes_reais": fatura_sem_solar_por_mes,
        "fatura_media_sem_solar": fatura_media_sem_solar,
        "compensado_por_mes_kwh": serie_faturas["compensado_por_mes"],
        "saldo_creditos_por_mes_kwh": serie_faturas["saldo_creditos_por_mes"],
        "fatura_media_com_solar": fatura_media_com_solar,
        "reducao_percentual_fatura": reducao_percentual_fatura,
        # ---------------------------------------------------------------
        "tarifa_calculada": tarifa,
        "economia_mensal_media": economia_media_mensal,
        "economia_anual": economia_anual,
        # --- campos de custo da correcao T1 ---
        # custo_paineis e custo_inversor DEIXARAM DE EXISTIR: o custo nao e
        # mais montado peca por peca. No lugar deles vem a decomposicao que
        # a propria Greener publica - equipamento (kit) e servico de
        # integracao -, que somam exatamente o custo total.
        "custo_equipamentos": custos["custo_equipamentos"],
        "custo_servico_instalacao": custos["custo_servico_instalacao"],
        "custo_total_sistema": custo_total,
        "custo_por_wp": custos["preco_por_wp"],
        # True quando o sistema e menor que 2 kWp, porte que a pesquisa da
        # Greener nao mede. A tela usa isso para avisar o usuario.
        "custo_fora_da_faixa_medida": custos["fora_da_faixa_medida"],
        "referencia_precos": REFERENCIA_PRECOS,
        "payback_meses": payback,
        # --- novos campos dos itens 28 e 11 (06/10/2026): retorno mes a mes ---
        # payback_meses (acima) passou a ser o do fluxo mes a mes. A conta
        # simples (custo / economia de hoje) vem em payback_simples_meses -
        # e o numero do TCC (Equacao 11 do artigo). retorno_por_ano tem uma
        # linha por ano civil, da instalacao ate o ano em que o sistema se
        # paga: ano, meses, percentual_fio_b, economia, economia_por_mes e
        # acumulado. E dali que a tela tira a tabela do retorno: nenhuma
        # conta financeira no template (regra do T2b).
        "payback_simples_meses": payback_simples,
        "retorno_por_ano": retorno["anos"],
        "retorno_inicio_ano": retorno["inicio_ano"],
        "retorno_inicio_mes": retorno["inicio_mes"],
        "degradacao_anual_modulos": DEGRADACAO_ANUAL_MODULOS,
        "percentual_fio_b_informado": ano_fio_b is None,
        # True quando a economia por mes do ultimo ano da tabela fica abaixo da
        # de hoje (meio centavo de tolerancia). E False onde o minimo da conta
        # prende a economia (art. 655-I): ali a escalada do Fio B nao a muda, e
        # a tela nao pode dizer que ela cai.
        "economia_diminui": (retorno["anos"][-1]["economia_por_mes"]
                             < economia_media_mensal - 0.005),
        # --- FASE 4, N2 (04/11/2026): longo prazo (25 anos) ---
        # longo_prazo: o caso "a cobranca fica no Fio B" (100% de 2029 em
        # diante, premissa provisoria); longo_prazo_pior: a cobranca maxima
        # que a lei permite de 2029 em diante (None quando nao ha como
        # calcular, ou quando o percentual do Fio B foi fixado na chamada).
        # Cada um: economia, custos, lucro, tir, vpl_poupanca, vpl_tesouro,
        # payback_descontado_poupanca, payback_meses. Nenhuma conta no template.
        "longo_prazo": longo_prazo,
        "longo_prazo_pior": longo_prazo_pior,
        # --- FASE 4, CURVA DO DINHEIRO ACUMULADO (20/11/2026) ---
        # Uma linha por ano civil ate os 25 anos (calculo.retorno_mes_a_mes,
        # "anos_prazo"): ano, meses, percentual_fio_b, economia, custos,
        # economia_por_mes, acumulado, mes_fim e saldo (acumulado - custo). As
        # linhas ate o ano do retorno sao as mesmas de retorno_por_ano. O
        # grafico e a tabela de "Ver os numeros" so leem isto (regra do T2b).
        # saldo_por_ano_pior: o mesmo para o pior caso de 2029 (None quando
        # longo_prazo_pior e None).
        "saldo_por_ano": retorno["anos_prazo"],
        "saldo_por_ano_pior": saldo_por_ano_pior,
        "cobranca_maxima_pos_2029": cobranca_maxima,
        "cobranca_maxima_estimada": cobranca_maxima_estimada,
        "oem_anual_reais": custo_total * OEM_ANUAL_FRACAO,
        "troca_inversor_reais": custo_total * TROCA_INVERSOR_FRACAO,
        "troca_inversor_apos_anos": TROCA_INVERSOR_MES // 12,
        "fonte_premissas_epe": FONTE_PREMISSAS_EPE,
        "poupanca_real_anual": POUPANCA_REAL_ANUAL,
        "poupanca_periodo": POUPANCA_PERIODO,
        "fonte_poupanca": FONTE_POUPANCA,
        "tesouro_real_anual": TESOURO_REAL_LIQUIDO_ANUAL,
    }


# =======================================================================
# TESTE - roda a simulacao completa, do jeito que o usuario vai usar
# =======================================================================
if __name__ == "__main__":
    # CORRECAO T15 (15/09/2026): "opcao_painel" saiu desta chamada. A
    # plataforma escolhe o modulo sozinha, e o teste precisa exercitar o
    # caminho que o usuario de fato percorre. Para reproduzir um caso de
    # validacao com modulo forcado, basta passar opcao_painel de volta.
    resultado = simular(
        cidade="Guaira, PR, Brasil",
        consumo_medio_kwh=350,
        valor_fatura_reais=262.50,
    )

    if "erro" in resultado:
        print(resultado["erro"])
    else:
        print(f"Cidade encontrada:        {resultado['cidade_encontrada']}")
        print(f"HSP medio anual:          {resultado['hsp_medio_anual']:.2f}")
        # --- bloco novo da correcao T15 -------------------------------
        print(f"Modulo escolhido:         {resultado['modulo_modelo']} "
              f"({resultado['modulo_potencia_wp']} Wp, celula "
              f"{resultado['modulo_formato_celula_mm']} mm)")
        print(f"  escolhido pela plataforma: {resultado['modulo_escolhido_pela_plataforma']}"
              f" | fonte: {resultado['modulo_fonte_datasheet']}")
        for descartado in resultado["modulos_descartados"]:
            print(f"  descartado: {descartado['modelo']} -> {descartado['motivo']}")
        print(f"Inversor escolhido:       {resultado['inversor_modelo']} "
              f"({resultado['inversor_familia']}, corrente "
              f"{resultado['inversor_classe_corrente']})")
        print(f"Arranjo:                  "
              f"{'+'.join(str(x) for x in resultado['arranjo_modulos_por_string'])} "
              f"modulos ({resultado['arranjo_strings']} string(s))")
        print(f"  tensao maxima a frio:   {resultado['arranjo_tensao_maxima_a_frio_v']:.1f} V "
              f"(limite {CATALOGO_INVERSORES[resultado['inversor_modelo']]['tensao_max_v']:.0f} V)")
        print(f"  Vmp a quente:           {resultado['arranjo_tensao_mpp_a_quente_v']:.1f} V "
              f"(piso do MPPT {CATALOGO_INVERSORES[resultado['inversor_modelo']]['mppt_min_v']:.0f} V)")
        print(f"  Vmp a frio:             {resultado['arranjo_tensao_mpp_a_frio_v']:.1f} V "
              f"(topo do MPPT {CATALOGO_INVERSORES[resultado['inversor_modelo']]['mppt_max_v']:.0f} V)")
        print(f"  excesso de corrente:    {resultado['arranjo_excesso_corrente']*100:.2f}% "
              f"(limiar {resultado['excesso_corrente_aceitavel']*100:.0f}%)")
        print(f"  verificacao aprovada:   {resultado['arranjo_aprovado']}")
        if resultado["arranjo_subiu_pelo_minimo_eletrico"]:
            print(f"  ATENCAO: o arranjo subiu de "
                  f"{resultado['numero_paineis_por_energia']} para "
                  f"{resultado['numero_paineis']} modulos pelo MINIMO ELETRICO")
        # --------------------------------------------------------------
        print(f"Numero de paineis:        {resultado['numero_paineis']}")
        print(f"Potencia instalada:       {resultado['potencia_instalada_kwp']:.2f} kWp")
        print(f"Potencia do inversor:     {resultado['potencia_inversor_kw']:.2f} kW "
              f"(calculado {resultado['potencia_inversor_calculada_kw']:.2f} kW, "
              f"Pnom ratio {resultado['pnom_ratio']:.2f})")
        print(f"Geracao anual:            {resultado['geracao_anual_kwh']:.0f} kWh")
        print(f"Consumo anual:            {resultado['consumo_anual_kwh']:.0f} kWh")
        print(f"Excedente de geracao:     {resultado['excedente_anual_kwh']:.0f} kWh "
              f"({resultado['excedente_percentual']:.1f}%)")
        print(f"Energia compensavel (T2): {resultado['energia_compensavel_anual_kwh']:.0f} kWh")
        print(f"Tarifa calculada:         R$ {resultado['tarifa_calculada']:.2f}/kWh")
        print(f"Equipamentos (kit):       R$ {resultado['custo_equipamentos']:.2f}")
        print(f"Instalacao e servicos:    R$ {resultado['custo_servico_instalacao']:.2f}")
        print(f"Custo total do sistema:   R$ {resultado['custo_total_sistema']:.2f} "
              f"(R$ {resultado['custo_por_wp']:.2f}/Wp)")
        print(f"Economia mensal media:    R$ {resultado['economia_mensal_media']:.2f}")
        print(f"Economia anual:           R$ {resultado['economia_anual']:.2f}")
        print(f"Payback:                  {resultado['payback_meses']:.1f} meses")
