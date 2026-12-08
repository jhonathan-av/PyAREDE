
# Autor:Athur Neves de Paula
# Vesão 01

"""
Enumerações utilizadas para representar seções, campos, comandos
e relatórios do ANAREDE.

Requer Python 3.11 ou superior devido ao uso de StrEnum.
"""

from enum import StrEnum, auto


# ============================================================
# SEÇÕES DOS ARQUIVOS PWF
# ============================================================

class Sect(StrEnum):
    """Seções de dados manipuladas nos arquivos PWF."""

    DBAR = "DBAR"
    DLIN = "DLIN"
    DINJ = "DINJ"


# ============================================================
# CAMPOS DA SEÇÃO DBAR
# ============================================================

class DBAR(StrEnum):
    """Campos dos registros de barras da seção DBAR."""

    numero = auto()  # Número de identificação da barra CA.
    O = auto()       # Operação do registro: adição, eliminação ou modificação.
    E = auto()       # Estado operativo da barra.
    T = auto()       # Tipo: 0 = PQ; 1 = PV; 2 = referência; 3 = PQ com limite de tensão.
    Gb = auto()      # Grupo-base de tensão.
    nome = auto()    # Nome da barra.
    Gl = auto()      # Grupo de limites de tensão.
    V = auto()       # Magnitude da tensão, em p.u.
    A = auto()       # Ângulo da tensão, em graus.
    Pg = auto()      # Potência ativa gerada, em MW.
    Qg = auto()      # Potência reativa gerada, em Mvar.
    Qn = auto()      # Limite mínimo de geração reativa, em Mvar.
    Qm = auto()      # Limite máximo de geração reativa, em Mvar.
    Bc = auto()      # Número da barra cuja tensão é controlada.
    Pl = auto()      # Potência ativa demandada, em MW.
    Ql = auto()      # Potência reativa demandada, em Mvar.
    Sh = auto()      # Potência reativa do elemento shunt, em Mvar.
    Are = auto()     # Número da área elétrica da barra.
    Vf = auto()      # Tensão usada na definição do modelo de carga.
    Mv = auto()      # Modo de visualização da barra.
    A1 = auto()      # Agregador genérico 1.
    A2 = auto()      # Agregador genérico 2.
    A3 = auto()      # Agregador genérico 3.
    A4 = auto()      # Agregador genérico 4.
    A5 = auto()      # Agregador genérico 5.


# ============================================================
# CAMPOS DA SEÇÃO DLIN
# ============================================================

class DLIN(StrEnum):
    """Campos dos registros de linhas e transformadores da seção DLIN."""

    De = auto()      # Número da barra da extremidade DE.
    De_Off = auto()  # Estado da extremidade DE: L = ligada; D = desligada.
    O = auto()       # Operação: A = adição; E = eliminação; M = modificação.
    Pa_Off = auto()  # Estado da extremidade PARA: L = ligada; D = desligada.
    Para = auto()    # Número da barra da extremidade PARA.
    Nc = auto()      # Número de identificação do circuito em paralelo.
    E = auto()       # Estado operativo do circuito: L = ligado; D = desligado.
    P = auto()       # Proprietário: F = área da barra DE; T = área da barra PARA.
    Man = auto()     # Transformador manobrável: S = sim; N = não.
    R = auto()       # Resistência série do circuito, em porcentagem.
    X = auto()       # Reatância série do circuito, em porcentagem.
    Mvar = auto()    # Susceptância shunt total, em Mvar; negativa para reator.
    Tap = auto()     # Tap atual ou estimado, em p.u., referido à barra DE.
    Tmn = auto()     # Tap mínimo do transformador LTC, em p.u.
    Tmx = auto()     # Tap máximo do transformador LTC, em p.u.
    Phs = auto()     # Ângulo do transformador defasador, em graus.
    Bc = auto()      # Barra controlada pelo transformador LTC.
    Cn = auto()      # Capacidade normal de carregamento, em MVA.
    Ce = auto()      # Capacidade de emergência, em MVA.
    Ns = auto()      # Número de posições de tap, incluindo os limites.
    Cq = auto()      # Capacidade do equipamento limitante, em MVA.
    A1 = auto()      # Agregador genérico 1.
    A2 = auto()      # Agregador genérico 2.
    A3 = auto()      # Agregador genérico 3.
    A4 = auto()      # Agregador genérico 4.
    A5 = auto()      # Agregador genérico 5.


# ============================================================
# OPÇÕES DE EXECUÇÃO DO FLUXO DE POTÊNCIA
# ============================================================

class EXLF(StrEnum):
    """
    Comandos EXLF utilizados na execução do fluxo de potência.

    Os valores já incluem o código de execução EXLF e podem ser
    gravados diretamente no script enviado ao ANAREDE.
    """

    NEWT = "EXLF NEWT"
    PART = "EXLF PART"
    NEWT_FLAT = "EXLF NEWT FLAT"
    NEWT_FLAT_QLIM = "EXLF NEWT FLAT QLIM"


# ============================================================
# OPÇÕES DE RELATÓRIO
# ============================================================

class RELA(StrEnum):
    """
    Comandos utilizados para solicitar relatórios ao ANAREDE.

    A opção FILE determina a gravação dos relatórios em arquivo.
    """

    RLIN_RBAR = "RELA RLIN RBAR FILE"


# ============================================================
# CAMPOS DO RELATÓRIO RBAR
# ============================================================

class RBAR(StrEnum):
    """Campos extraídos do relatório de barras RBAR."""

    numero = auto()  # Número da barra.
    nome = auto()    # Nome da barra.
    tp = auto()      # Tipo: 0 = PQ; 1 = PV; 2 = referência; 3 = PQ com limite.
    mod = auto()     # Magnitude da tensão, em p.u.
    ang = auto()     # Ângulo da tensão, em graus.
    gmw = auto()     # Potência ativa gerada, em MW.
    gmvar = auto()   # Potência reativa gerada, em Mvar.
    imw = auto()     # Injeção equivalente de potência ativa, em MW.
    imvar = auto()   # Injeção equivalente de potência reativa, em Mvar.
    cmw = auto()     # Potência ativa da carga, em MW.
    cmvar = auto()   # Potência reativa da carga, em Mvar.
    ccmw = auto()    # Potência ativa associada ao elo CC, em MW.
    ccmvar = auto()  # Potência reativa associada ao elo CC, em Mvar.
    smvar = auto()   # Potência reativa do elemento shunt, em Mvar.
    shueq = auto()   # Potência reativa do shunt equivalente de linha, em Mvar.
    mmw = auto()     # Potência ativa do motor de indução, em MW.
    mmvar = auto()   # Potência reativa do motor de indução, em Mvar.
    est = auto()     # Estado operativo da barra.


# ============================================================
# GRUPOS DE CAMPOS DO RELATÓRIO RLIN
# ============================================================

class RLIN(StrEnum):
    """
    Grupos de dados identificados durante a leitura do relatório RLIN.

    O relatório pode distribuir as informações de uma mesma barra ou
    circuito em mais de uma linha. Esses grupos auxiliam o processo
    de classificação das linhas lidas.
    """

    de1 = auto()   # Primeiro grupo de informações da barra DE.
    de2 = auto()   # Segundo grupo de informações da barra DE.
    para = auto()  # Informações da barra PARA e do circuito.


class RLINde1(StrEnum):
    """Primeiro grupo de campos da barra DE no relatório RLIN."""

    num_de = auto()  # Número da barra DE.
    kv = auto()      # Tensão-base nominal da barra DE, em kV.
    tp = auto()      # Tipo da barra DE.
    mod = auto()     # Magnitude da tensão da barra DE, em p.u.
    gmw = auto()     # Potência ativa gerada na barra DE, em MW.
    imw = auto()     # Injeção equivalente ativa na barra DE, em MW.
    cmw = auto()     # Potência ativa da carga na barra DE, em MW.
    ccmw = auto()    # Potência ativa associada ao elo CC, em MW.
    smvar = auto()   # Potência reativa do elemento shunt, em Mvar.
    mmw = auto()     # Potência ativa do motor de indução, em MW.


class RLINde2(StrEnum):
    """Segundo grupo de campos da barra DE no relatório RLIN."""

    nome_de = auto()  # Nome da barra DE.
    ang = auto()      # Ângulo da tensão da barra DE, em graus.
    gmvar = auto()    # Potência reativa gerada, em Mvar.
    imvar = auto()    # Injeção equivalente reativa, em Mvar.
    cmvar = auto()    # Potência reativa da carga, em Mvar.
    ccmvar = auto()   # Potência reativa associada ao elo CC, em Mvar.
    shueq = auto()    # Potência reativa do shunt equivalente, em Mvar.
    mmvar = auto()    # Potência reativa do motor de indução, em Mvar.


class RLINpara(StrEnum):
    """Campos do circuito e da barra PARA no relatório RLIN."""

    MVA_NOM = auto()   # Capacidade nominal do circuito, em MVA.
    MVA_EMR = auto()   # Capacidade de emergência do circuito, em MVA.
    MVA_EQP = auto()   # Capacidade do equipamento limitante, em MVA.
    FLUXO_PERC = auto()  # Carregamento do circuito, em porcentagem.

    num_para = auto()   # Número da barra PARA.
    nome_para = auto()  # Nome da barra PARA.
    nc = auto()         # Número do circuito em paralelo.

    flowmw = auto()     # Fluxo de potência ativa, em MW.
    flowmvar = auto()   # Fluxo de potência reativa, em Mvar.
    MVA_Vd = auto()     # Magnitude do fluxo de potência aparente, em MVA.

    TAP = auto()        # Tap do transformador, em p.u.
    TAPcod = auto()     # Código ou indicador associado ao tap.
    DEFAS = auto()      # Ângulo de defasagem do transformador, em graus.
    TIE = auto()        # Indicador de circuito de interligação entre áreas.

    lossMW = auto()     # Perda de potência ativa no circuito, em MW.
    lossMvar = auto()   # Perda de potência reativa no circuito, em Mvar.

    vMODopen = auto()   # Magnitude da tensão no circuito aberto, em p.u.
    vANGopen = auto()   # Ângulo da tensão no circuito aberto, em graus.
