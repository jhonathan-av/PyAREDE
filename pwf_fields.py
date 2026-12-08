# Autor:Athur Neves de Paula
# Versão 01

from pwf_enums import DBAR, DLIN, RBAR, RLINde1, RLINde2, RLINpara

# DBAR
# Posições baseadas no formato PWF
# (Num)OETGb(   nome   )Gl( V)( A)( Pg)( Qg)( Qn)( Qm)(Bc  )( Pl)( Ql)( Sh)Are(Vf)
nchars_dbar = {
    DBAR.numero: 5,     # Número de identificação da barra CA.
    DBAR.O: 1,          # Operação
    DBAR.E: 1,          # Estado
    DBAR.T: 1,          # Tipo: 0 - PQ | 1 - PV | 2 - Vteta | 3 - PQ (com limite de tensão)
    DBAR.Gb: 2,         # Grupo Base de Tensão
    DBAR.nome: 12,      # Nome
    DBAR.Gl: 2,         # Grupo de Limite de Tensão
    DBAR.V: 4,          # Tensão
    DBAR.A: 4,          # Ângulo
    DBAR.Pg: 5,         # Geração Ativa
    DBAR.Qg: 5,         # Geração Reativa
    DBAR.Qn: 5,         # Geração Reativa Mínima
    DBAR.Qm: 5,         # Geração Reativa Máxima
    DBAR.Bc: 6,         # Barra Controlada
    DBAR.Pl: 5,         # Potência ativa demandada
    DBAR.Ql: 5,         # Potência reativa demandada
    DBAR.Sh: 5,         # Capacitor Reativo
    DBAR.Are: 3,        # Área
    DBAR.Vf: 4,         # Tensão Para Definição de Carga
    DBAR.Mv: 1,         # Modo de Visualização
    DBAR.A1: 1,         # Agregador 1
    DBAR.A2: 1,         # Agregador 2
    DBAR.A3: 1,         # Agregador 3
    DBAR.A4: 1,         # Agregador 4
    DBAR.A5: 1          # Agregador 5
    }

# DLIN
# Posições baseadas no formato PWF
# (De )d O d(Pa )NcEP ( R% )( X% )(Mvar)(Tap)(Tmn)(Tmx)(Phs)(Bc  )(Cn)(Ce)Ns
nchars_dlin = {
    DLIN.De: 5,         # Barra DE (extremidade "de") do circuito.  
    DLIN.De_Off: 1,     # Abertura da Barra: L (ligado) / D (desligado).
    DLIN.O: 2,          # Operação: A=adição, E=eliminação, M=modificação.  
    DLIN.Pa_Off: 2,     # Abertura da Barra: L (ligado) / D (desligado).
    DLIN.Para: 5,       # Barra PARA (extremidade "para") do circuito.  
    DLIN.Nc: 2,         # Número do circuito em paralelo.  
    DLIN.E: 1,          # Estado operativo do circuito: L (ligado) / D (desligado).  
    DLIN.P: 1,          # Proprietário: F (área da barra DE) / T (área da barra PARA).  
    DLIN.Man: 1,        # Campo exclusivo para uso com transformadores: S se o transformador for manobrável N se o transformador for não manobrável
    DLIN.R: 6,          # Resistência série do circuito, em %. (Trafo: no tap nominal; por unidade na modelagem de trafo)  
    DLIN.X: 6,          # Reatância série do circuito, em %. (Trafo: no tap nominal; por unidade na modelagem de trafo)  
    DLIN.Mvar: 6,       # Susceptância shunt TOTAL do circuito, em Mvar (sinal <0 para reator).  
    DLIN.Tap: 5,        # Tap atual (ou estimado) do trafo, em p.u., referido à barra DE.  
    DLIN.Tmn: 5,        # Tap mínimo do trafo LTC, em p.u.  
    DLIN.Tmx: 5,        # Tap máximo do trafo LTC, em p.u.  
    DLIN.Phs: 5,        # Ângulo de defasagem (graus) para trafo defasador (aplicado em relação à DE).  
    DLIN.Bc: 6,         # Barra controlada (controle remoto de tensão quando LTC está ativo).  
    DLIN.Cn: 4,         # Capacidade de carregamento NORMAL do circuito (MVA). (Trafo: por unidade)  
    DLIN.Ce: 4,         # Capacidade de carregamento EMERGÊNCIA (MVA). (Trafo: por unidade)  
    DLIN.Ns: 2,         # Número de TAPS (posições) do trafo (inclui tap min e max).  
    DLIN.Cq: 4,         # Capacidade de EQUIPAMENTO limitante (MVA). (Trafo: por unidade)  
    DLIN.A1: 3,         # Agregador genérico 1 (ocorrência).  
    DLIN.A2: 3,         # Agregador genérico 2 (ocorrência).  
    DLIN.A3: 3,         # Agregador genérico 3 (ocorrência).  
    DLIN.A4: 3,         # Agregador genérico 4 (ocorrência).
    DLIN.A5: 3,         # Agregador genérico 5 (ocorrência).
    }

#RBAR

nchars_rbar = {
    RBAR.numero: 7,     # Número da barra
    RBAR.nome: 13,      # Nome da barra
    RBAR.tp: 3,         # Tipo da barra (0=PQ, 1=PV, 2=Slack)
    RBAR.mod: 6,        # Módulo da tensão (p.u.)
    RBAR.ang: 6,        # Ângulo da tensão (graus)
    RBAR.gmw: 8,        # Geração ativa (MW)
    RBAR.gmvar: 8,      # Geração reativa (Mvar)
    RBAR.imw: 8,        # Injeção equivalente ativa (MW)
    RBAR.imvar: 8,      # Injeção equivalente reativa (Mvar)
    RBAR.cmw: 8,        # Carga ativa (MW)
    RBAR.cmvar: 8,      # Carga reativa (Mvar)
    RBAR.ccmw: 8,       # Elo CC ativo (MW)
    RBAR.ccmvar: 8,     # Elo CC reativo (Mvar)
    RBAR.smvar: 8,      # Shunt reativo (Mvar)
    RBAR.shueq: 8,      # Shunt equivalente (Mvar)
    RBAR.mmw: 8,        # Motor ativo (MW)
    RBAR.mmvar: 8,      # Motor reativo (Mvar)
    RBAR.est: 4         # Estado da barra (LIG/DESL)
    }

# ============================================================
# RLIN
# ============================================================

# ------------------------------------------------------------
# Bloco 1 do relatório RLIN:
# Dados principais da barra DE (origem do ramo)
#
# Cabeçalho típico:
#   NUM.  KV TIPO   MOD/     MW/     MW/     MW/      MW/      Mvar/     MW/
# ------------------------------------------------------------
nchars_rlin_de1 = {
    RLINde1.num_de: 7,   # Número da barra DE (barra de origem do ramo)
    RLINde1.kv: 5,       # Nível de tensão nominal da barra DE (kV)
    RLINde1.tp: 3,       # Tipo da barra (0=PQ, 1=PV, 2=Slack)
    RLINde1.mod: 8,      # Módulo da tensão da barra DE (p.u.)
    RLINde1.gmw: 8,      # Geração ativa na barra DE (MW)
    RLINde1.imw: 8,      # Injeção equivalente ativa na barra DE (MW)
    RLINde1.cmw: 8,      # Carga ativa na barra DE (MW)
    RLINde1.ccmw: 12,    # Potência ativa do elo CC na barra DE (MW)
    RLINde1.smvar: 8,    # Shunt reativo na barra DE (Mvar)
    RLINde1.mmw: 8,      # Potência ativa de motor na barra DE (MW)
}

# ------------------------------------------------------------
# Bloco 2 do relatório RLIN:
# Continuação dos dados da barra DE
#
# Cabeçalho típico:
#        NOME       ANG     Mvar    Mvar    Mvar     Mvar      EQUIV    Mvar
# ------------------------------------------------------------
nchars_rlin_de2 = {
    RLINde2.nome_de: 14,  # Nome da barra DE
    RLINde2.ang: 9,       # Ângulo da tensão da barra DE (graus)
    RLINde2.gmvar: 8,     # Geração reativa na barra DE (Mvar)
    RLINde2.imvar: 8,     # Injeção equivalente reativa na barra DE (Mvar)
    RLINde2.cmvar: 8,     # Carga reativa na barra DE (Mvar)
    RLINde2.ccmvar: 12,   # Potência reativa do elo CC na barra DE (Mvar)
    RLINde2.shueq: 8,     # Shunt equivalente na barra DE (Mvar)
    RLINde2.mmvar: 8,     # Potência reativa de motor na barra DE (Mvar)
}

# ------------------------------------------------------------
# Bloco 3 do relatório RLIN:
# Dados do circuito / ramo saindo da barra DE para a barra PARA
#
# Cabeçalho típico:
#                        MVA_NOM MVA_EMR MVA_EQP   FLUXO %   SHUNT L         NUM.      NOME     NC    MW     Mvar  MVA/V_d   TAP  DEFAS TIE    MW      Mvar    MOD   ANG  UOp UMx 
# X-------------X-------X-------X-------X-------X-----------X-------X-------X-----X------------X--X-------X-------X-------X------X-----X---X--------X--------X-----X-----X---X---X
# Observação:
# - Esse bloco é o mais importante para análise de fluxos em linhas.
# - Os 31 primeiros caracteres incluem o deslocamento até o campo MVA_NOM.
# ------------------------------------------------------------
nchars_rlin_para = {
    RLINpara.MVA_NOM: 31,     # Capacidade nominal do circuito/ramo (MVA)
    RLINpara.MVA_EMR: 8,      # Capacidade de emergência do circuito/ramo (MVA)
    RLINpara.MVA_EQP: 8,      # Capacidade do equipamento limitante (MVA)
    RLINpara.FLUXO_PERC: 12,  # Percentual de carregamento do ramo (%)
    RLINpara.num_para: 22,    # Número da barra PARA (barra de destino)
    RLINpara.nome_para: 13,   # Nome da barra PARA
    RLINpara.nc: 3,           # Número do circuito em paralelo
    RLINpara.flowmw: 8,       # Fluxo de potência ativa no ramo (MW)
    RLINpara.flowmvar: 8,     # Fluxo de potência reativa no ramo (Mvar)
    RLINpara.MVA_Vd: 8,       # Potência aparente do ramo / indicador MVA-Vd do relatório
    RLINpara.TAP: 6,          # Valor do tap do transformador, quando aplicável
    RLINpara.TAPcod: 1,       # Código/indicador do tap (*, F, etc.)
    RLINpara.DEFAS: 6,        # Defasagem angular do transformador (graus)
    RLINpara.TIE: 4,          # Indicador TIE / interligação, conforme layout do relatório
    RLINpara.lossMW: 9,       # Perdas ativas no ramo (MW)
    RLINpara.lossMvar: 9,     # Perdas reativas no ramo (Mvar)
    RLINpara.vMODopen: 6,     # Módulo da tensão em condição de circuito aberto (p.u.)
    RLINpara.vANGopen: 6,     # Ângulo da tensão em condição de circuito aberto (graus)
}
