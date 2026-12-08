# Autor:Athur Neves de Paula
# Versão 05

"""Funções de geração, execução e pós-processamento de casos do ANAREDE."""

from __future__ import annotations

import re
import subprocess
import time
from copy import deepcopy
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from pwf_enums import DBAR, RBAR, RLINde1, RLINpara, Sect
from pwf_fields import nchars_dbar, nchars_rbar, nchars_rlin_de1, nchars_rlin_para


# ============================================================
# CONSTANTES E PADRÕES DOS RELATÓRIOS
# ============================================================

ENCODING_ANAREDE = "latin-1"
MARCADOR_FIM_SECAO = "99999"
MARCADOR_FIM_ARQUIVO = "FIM"

_RE_DIVERGENTE = re.compile(
    r"\*{3}\s*CASO\s+DIVERGENTE\s*\*{3}",
    re.IGNORECASE,
)
_RE_NAO_CONVERGENTE = re.compile(
    r"(?:\*{3}\s*CASO\s+NAO\s+CONVERGENTE\s*\*{3}"
    r"|SISTEMA\s+CA\s+NAO\s+CONVERGENTE)",
    re.IGNORECASE,
)


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def _texto_para_float(valor: Any) -> float:
    """Converte valores numéricos com ponto ou vírgula decimal."""
    texto = str(valor).strip().replace("%", "").replace(",", ".")
    return float(texto)


def _extrair_numero_caso(caso: Any) -> int | str:
    """Extrai o sufixo numérico de nomes como IEEE30_24."""
    resultado = re.search(r"(\d+)$", str(caso).strip())
    return int(resultado.group(1)) if resultado else str(caso)


def nome_chave(chave: Any) -> str:
    """Retorna o nome de uma enumeração ou a representação textual da chave."""
    return chave.name if hasattr(chave, "name") else str(chave)


def line_safe_slice(texto: str, inicio: int, fim: int) -> str:
    """Recorta uma linha de largura fixa sem falhar em linhas curtas."""
    if inicio >= len(texto):
        return ""
    return texto[inicio:min(fim, len(texto))]


def eh_inteiro(valor: Any) -> bool:
    """Verifica se o conteúdo representa um número inteiro não negativo."""
    return str(valor).strip().isdigit()


def eh_float(valor: Any) -> bool:
    """Verifica se o conteúdo representa um número real."""
    texto = str(valor).strip()
    if not texto:
        return False
    try:
        _texto_para_float(texto)
        return True
    except (TypeError, ValueError):
        return False


def formatar_para_nchars(numero: float, largura: int) -> str:
    """Formata um número para um campo de largura fixa do arquivo PWF."""
    numero = float(numero)

    for casas_decimais in range(4, -1, -1):
        if casas_decimais:
            texto = f"{numero:.{casas_decimais}f}".rstrip("0").rstrip(".")
        else:
            texto = str(int(round(numero)))

        if len(texto) <= largura:
            return texto.rjust(largura)

    texto_cientifico = f"{numero:.1e}"
    if len(texto_cientifico) <= largura:
        return texto_cientifico.rjust(largura)

    raise ValueError(
        f"O valor {numero} não cabe em um campo de {largura} caracteres."
    )


def myreadlines(
    arquivo: Path,
    wait_time: float = 1.0,
    timeout: float = 300.0,
) -> list[str]:
    """Aguarda a criação de um arquivo e retorna suas linhas."""
    arquivo = Path(arquivo)
    inicio = time.monotonic()

    while time.monotonic() - inicio <= timeout:
        if arquivo.is_file():
            try:
                return arquivo.read_text(
                    encoding=ENCODING_ANAREDE,
                    errors="ignore",
                ).splitlines(keepends=True)
            except OSError:
                pass
        time.sleep(wait_time)

    raise TimeoutError(f"Tempo limite atingido. Arquivo não criado: {arquivo}")


def ler_arquivo_base(arquivo_base: Path) -> list[str]:
    """Lê um arquivo PWF preservando as quebras de linha."""
    return Path(arquivo_base).read_text(
        encoding=ENCODING_ANAREDE,
        errors="strict",
    ).splitlines(keepends=True)


def encontrar_secao(
    linhas_caso: list[str],
    secao: str,
) -> tuple[Optional[int], Optional[int]]:
    """Localiza o intervalo de dados de uma seção delimitada por 99999."""
    nome_secao = str(secao).strip().upper()
    inicio: Optional[int] = None

    for indice, linha in enumerate(linhas_caso):
        conteudo = linha.strip().upper()

        if conteudo == nome_secao:
            inicio = indice + 2
            continue

        if inicio is not None and conteudo == MARCADOR_FIM_SECAO:
            return inicio, indice

    return inicio, None


def encontrar_secao_por_nome(
    linhas_caso: list[str],
    nome_secao: str,
) -> tuple[Optional[int], Optional[int]]:
    """Compatibilidade com chamadas antigas de localização por nome."""
    return encontrar_secao(linhas_caso, nome_secao)


def ler_linha(linha: str, larguras: dict[Any, int]) -> dict[Any, str]:
    """Lê uma linha de largura fixa segundo o dicionário de campos."""
    campos: dict[Any, str] = {}
    inicio = 0

    for campo, largura in larguras.items():
        fim = inicio + largura
        campos[campo] = linha[inicio:fim].strip()
        inicio = fim

    return campos


def escrever_linha(campos: dict[Any, Any], larguras: dict[Any, int]) -> str:
    """Reconstrói uma linha de largura fixa na ordem das larguras."""
    partes = []

    for campo, largura in larguras.items():
        valor = str(campos.get(campo, ""))
        if len(valor) > largura:
            raise ValueError(
                f"Campo {nome_chave(campo)} excede {largura} caracteres: {valor!r}"
            )
        partes.append(valor.rjust(largura))

    return "".join(partes) + "\n"


# ============================================================
# VERIFICAÇÃO DE CONVERGÊNCIA
# ============================================================

def ler_status_relatorio(caminho: Path) -> dict[str, Any]:
    """Classifica o relatório como convergente, divergente ou não convergente."""
    caminho = Path(caminho)

    if not caminho.is_file():
        return {
            "ok": False,
            "status": "ARQUIVO_NAO_ENCONTRADO",
            "msg": f"Arquivo não encontrado: {caminho.name}",
            "evidencia": None,
        }

    linhas = caminho.read_text(
        encoding=ENCODING_ANAREDE,
        errors="ignore",
    ).splitlines()

    for linha in linhas:
        if _RE_DIVERGENTE.search(linha):
            return {
                "ok": False,
                "status": "DIVERGENTE",
                "msg": "Caso divergente: resultados não confiáveis.",
                "evidencia": linha.strip(),
            }

        if _RE_NAO_CONVERGENTE.search(linha):
            return {
                "ok": False,
                "status": "NAO_CONVERGENTE",
                "msg": "Caso não convergente: resultados não confiáveis.",
                "evidencia": linha.strip(),
            }

    return {
        "ok": True,
        "status": "OK",
        "msg": "Caso convergente.",
        "evidencia": None,
    }


# ============================================================
# LEITURA E ESCRITA DA SEÇÃO DINJ
# ============================================================

def ler_linha_dinj(linha: str) -> dict[str, str]:
    """Lê os campos usados pelo PyAREDE em uma linha DINJ."""
    texto = linha.rstrip("\r\n")
    return {
        "numero": line_safe_slice(texto, 0, 5).strip(),
        "operacao": line_safe_slice(texto, 6, 7).strip(),
        "Pinj": line_safe_slice(texto, 8, 15).strip(),
        "Qinj": line_safe_slice(texto, 15, 22).strip(),
        "SHfic": line_safe_slice(texto, 22, 29).strip(),
        "FatPf": line_safe_slice(texto, 29, 36).strip(),
    }


def escrever_linha_dinj(campos: dict[str, Any]) -> str:
    """Reconstrói uma linha DINJ com os campos manipulados pelo PyAREDE."""
    numero = str(campos.get("numero", "")).strip().rjust(5)
    operacao = str(campos.get("operacao", "")).strip()[:1] or "A"
    pinj = str(campos.get("Pinj", "")).strip().rjust(7)
    qinj = str(campos.get("Qinj", "")).strip().rjust(7)
    shfic = str(campos.get("SHfic", "")).strip().rjust(7)
    fatpf = str(campos.get("FatPf", "")).strip().rjust(7)
    return f"{numero} {operacao} {pinj}{qinj}{shfic}{fatpf}\n"


def linha_dinj_valida(campos: dict[str, str]) -> bool:
    """Confirma se a linha DINJ contém um identificador de barra válido."""
    return str(campos.get("numero", "")).strip().isdigit()


def aplicar_fator_dg_em_dinj(
    linhas_caso: list[str],
    fator_dg: float,
) -> tuple[list[str], int]:
    """Aplica um fator às potências ativa e reativa da seção DINJ."""
    inicio, fim = encontrar_secao(linhas_caso, "DINJ")
    if inicio is None or fim is None:
        raise ValueError("Seção DINJ não encontrada no arquivo-base.")

    modificacoes = 0

    for indice in range(inicio, fim):
        linha = linhas_caso[indice]
        if not linha.strip() or linha.strip() == MARCADOR_FIM_SECAO:
            continue

        campos = ler_linha_dinj(linha)
        if not linha_dinj_valida(campos):
            continue

        alterou = False

        for campo in ("Pinj", "Qinj"):
            if not campos[campo]:
                continue
            try:
                valor_original = _texto_para_float(campos[campo])
                campos[campo] = formatar_para_nchars(
                    valor_original * float(fator_dg),
                    7,
                ).strip()
                alterou = True
            except (TypeError, ValueError):
                continue

        if alterou:
            linhas_caso[indice] = escrever_linha_dinj(campos)
            modificacoes += 1

    return linhas_caso, modificacoes


# ============================================================
# GERAÇÃO DOS CASOS E SCRIPT MESTRE
# ============================================================

def salvar_arquivo(
    arquivo_caso: Path,
    nome_caso: str,
    linhas_caso: list[str],
    exlf: str,
    rela: str,
) -> None:
    """Salva o caso e insere os comandos de execução antes do último FIM."""
    arquivo_caso = Path(arquivo_caso)
    arquivo_caso.parent.mkdir(parents=True, exist_ok=True)
    conteudo = "".join(linhas_caso)

    posicao_fim = conteudo.rfind(MARCADOR_FIM_ARQUIVO)
    if posicao_fim < 0:
        raise ValueError(f"Marcador FIM não encontrado em {arquivo_caso.name}.")

    comandos = (
        f"{exlf}\n"
        "ULOG\n"
        "4\n"
        f"OUT_{nome_caso}.DAT\n"
        f"{rela}\n"
    )
    conteudo = conteudo[:posicao_fim] + comandos + conteudo[posicao_fim:]
    arquivo_caso.write_text(conteudo, encoding=ENCODING_ANAREDE)
    print(f"Arquivo salvo: {arquivo_caso}")


def criar_script_mestre(casos: list[str], dir_tmp: Path) -> Path:
    """Cria o arquivo mestre que abre e executa os casos sequencialmente."""
    if not casos:
        raise ValueError("Nenhum caso foi fornecido para o script mestre.")

    comandos: list[str] = []
    for caso in casos:
        comandos.extend(("ULOG", "1", f"{caso}.PWF", "CASO"))

    comandos.extend(("DOSC", "TASKKILL /T /F /IM ANAREDE.EXE", "99999"))

    arquivo_mestre = Path(dir_tmp) / "arquivo_mestre.pwf"
    arquivo_mestre.write_text(
        "\n".join(comandos) + "\n",
        encoding=ENCODING_ANAREDE,
    )
    print(f"Script mestre criado: {arquivo_mestre}")
    return arquivo_mestre


def _aplicar_fator_dbar(
    linhas_caso: list[str],
    fator: float,
    modo_variacao: str,
) -> tuple[list[str], int]:
    """Aplica o fator de carga e/ou geração aos registros DBAR."""
    inicio, fim = encontrar_secao(linhas_caso, Sect.DBAR)
    if inicio is None or fim is None:
        raise ValueError("Seção DBAR não encontrada no arquivo-base.")

    modificacoes = 0
    campos_por_modo = {
        "carga": (DBAR.Pl, DBAR.Ql),
        "geracao": (DBAR.Pg, DBAR.Qg),
        "ambos": (DBAR.Pl, DBAR.Ql, DBAR.Pg, DBAR.Qg),
    }

    for indice in range(inicio, fim):
        linha = linhas_caso[indice]
        if not linha.strip():
            continue

        campos = ler_linha(linha, nchars_dbar)
        alterou_linha = False

        for campo in campos_por_modo[modo_variacao]:
            valor = campos.get(campo, "").strip()
            if not valor:
                continue
            try:
                novo_valor = _texto_para_float(valor) * fator
                campos[campo] = formatar_para_nchars(
                    novo_valor,
                    nchars_dbar[campo],
                ).strip()
                modificacoes += 1
                alterou_linha = True
            except (TypeError, ValueError):
                continue

        if alterou_linha:
            linhas_caso[indice] = escrever_linha(campos, nchars_dbar)

    return linhas_caso, modificacoes


def cria_casos(
    nome_caso_base: str,
    nome_simu: str,
    linhas_caso_base: list[str],
    dir_tmp: Path,
    exlf_set: str,
    rela_set: str,
    variacoes: list[float],
    modo_variacao: str = "carga",
    usar_dg: bool = False,
    variacoes_dg: Optional[list[float]] = None,
) -> list[str]:
    """Gera o caso-base e todos os cenários derivados."""
    modo = str(modo_variacao).strip().lower()
    if modo not in {"carga", "geracao", "ambos"}:
        raise ValueError("Modo inválido. Use 'carga', 'geracao' ou 'ambos'.")
    if not variacoes:
        raise ValueError("A lista de variações está vazia.")

    try:
        fatores = [float(valor) for valor in variacoes]
    except (TypeError, ValueError) as erro:
        raise ValueError("A curva principal contém valores inválidos.") from erro

    fatores_dg: Optional[list[float]] = None
    if usar_dg:
        if not variacoes_dg:
            raise ValueError("A geração distribuída foi ativada sem uma curva DG.")
        try:
            fatores_dg = [float(valor) for valor in variacoes_dg]
        except (TypeError, ValueError) as erro:
            raise ValueError("A curva DG contém valores inválidos.") from erro

        if len(fatores_dg) == 1:
            fatores_dg *= len(fatores)
        elif len(fatores_dg) != len(fatores):
            raise ValueError(
                "A curva DG deve ter a mesma quantidade de pontos da curva "
                "principal ou um único valor para replicação."
            )

    dir_tmp = Path(dir_tmp)
    dir_tmp.mkdir(parents=True, exist_ok=True)
    casos = [nome_caso_base]

    salvar_arquivo(
        dir_tmp / f"{nome_caso_base}.pwf",
        nome_caso_base,
        deepcopy(linhas_caso_base),
        exlf_set,
        rela_set,
    )

    for indice, fator in enumerate(fatores, start=1):
        linhas_caso = deepcopy(linhas_caso_base)
        linhas_caso, modificacoes = _aplicar_fator_dbar(
            linhas_caso,
            fator,
            modo,
        )

        mensagem_dg = ""
        if usar_dg and fatores_dg is not None:
            fator_dg = fatores_dg[indice - 1]
            linhas_caso, modificacoes_dg = aplicar_fator_dg_em_dinj(
                linhas_caso,
                fator_dg,
            )
            modificacoes += modificacoes_dg
            mensagem_dg = f" | fator_dg={fator_dg}"

        nome_caso = f"{nome_simu}_{indice}"
        casos.append(nome_caso)
        salvar_arquivo(
            dir_tmp / f"{nome_caso}.pwf",
            nome_caso,
            linhas_caso,
            exlf_set,
            rela_set,
        )
        print(
            f"Cenário {indice}: fator={fator}{mensagem_dg} | "
            f"modo={modo} | modificações={modificacoes}"
        )

    return casos


# ============================================================
# EXECUÇÃO DO ANAREDE
# ============================================================

def executar_anarede(
    arquivo_mestre: Path,
    anarede_executable: Path,
    timeout: float = 300.0,
) -> bool:
    """Inicia o ANAREDE com o arquivo mestre no Windows."""
    arquivo_mestre = Path(arquivo_mestre).resolve()
    executavel = Path(anarede_executable).resolve()

    if not arquivo_mestre.is_file():
        raise FileNotFoundError(f"Arquivo mestre não encontrado: {arquivo_mestre}")
    if not executavel.is_file():
        raise FileNotFoundError(f"Executável não encontrado: {executavel}")

    try:
        processo = subprocess.Popen(
            [str(executavel), str(arquivo_mestre)],
            cwd=str(arquivo_mestre.parent),
        )
        processo.wait(timeout=timeout)

        if processo.returncode not in (0, None):
            raise subprocess.CalledProcessError(
                processo.returncode,
                [str(executavel), str(arquivo_mestre)],
            )

        print("ANAREDE executado com sucesso.")
        return True

    except subprocess.TimeoutExpired:
        print("Tempo limite excedido. O ANAREDE pode continuar em execução.")
        return False
    except subprocess.CalledProcessError as erro:
        print(f"Falha na execução do ANAREDE: {erro}")
        return False
    except OSError as erro:
        print(f"Não foi possível iniciar o ANAREDE: {erro}")
        return False


# ============================================================
# LEITURA DOS RELATÓRIOS RBAR E RLIN
# ============================================================

def linha_rlin_para_valida(campos_para: dict[Any, Any]) -> bool:
    """Verifica se uma linha contém dados válidos de um ramo do RLIN."""
    num_para = campos_para.get(RLINpara.num_para, "")
    circuito = campos_para.get(RLINpara.nc, "")
    mva_nominal = campos_para.get(RLINpara.MVA_NOM, "")
    fluxo_ativo = campos_para.get(RLINpara.flowmw, "")

    return (
        eh_inteiro(num_para)
        and eh_inteiro(circuito)
        and (eh_float(mva_nominal) or eh_float(fluxo_ativo))
    )


def _montar_ramo_rlin(
    campos: dict[Any, str],
    num_de: str,
    kv_de: str,
) -> dict[str, str]:
    """Converte os campos do RLIN para o formato usado nas planilhas."""
    nomes = (
        "MVA_NOM",
        "MVA_EMR",
        "MVA_EQP",
        "FLUXO_PERC",
        "num_para",
        "nome_para",
        "nc",
        "flowmw",
        "flowmvar",
        "MVA_Vd",
        "TAP",
        "TAPcod",
        "DEFAS",
        "TIE",
        "lossMW",
        "lossMvar",
        "vMODopen",
        "vANGopen",
    )

    ramo = {"num_de": num_de, "kv_de": kv_de}
    for nome in nomes:
        chave = getattr(RLINpara, nome)
        ramo[nome] = str(campos.get(chave, "")).strip()
    return ramo


def ler_relatorios(
    caso: str,
    dir_tmp: Path,
) -> tuple[dict[str, dict[Any, str]], list[dict[str, str]], dict[str, Any]]:
    """Lê RBAR e RLIN de um relatório de saída do ANAREDE."""
    arquivo = Path(dir_tmp) / f"OUT_{caso}.DAT"
    linhas = myreadlines(arquivo)
    status = ler_status_relatorio(arquivo)

    if not status["ok"]:
        return {}, [], status

    rbar: dict[str, dict[Any, str]] = {}
    rlin: list[dict[str, str]] = []
    em_rbar = False
    em_rlin = False
    num_de_atual: Optional[str] = None
    kv_de_atual: Optional[str] = None
    ignorar_complemento = False

    for linha in linhas:
        texto = linha.rstrip("\r\n")
        conteudo = texto.strip()

        if "RELATORIO DE BARRAS CA DO SISTEMA" in texto:
            em_rbar, em_rlin = True, False
            continue

        if "RELATORIO COMPLETO DO SISTEMA" in texto:
            em_rbar, em_rlin = False, True
            num_de_atual = kv_de_atual = None
            ignorar_complemento = False
            continue

        if em_rbar:
            if conteudo and conteudo[0].isdigit():
                campos = ler_linha(linha, nchars_rbar)
                numero = str(campos.get(RBAR.numero, "")).strip()
                if numero.isdigit():
                    rbar[numero] = campos
            continue

        if not em_rlin:
            continue

        if "TOTAIS DA AREA" in texto:
            em_rlin = False
            num_de_atual = kv_de_atual = None
            ignorar_complemento = False
            continue

        if "................" in texto:
            num_de_atual = kv_de_atual = None
            ignorar_complemento = False
            continue

        if (
            not conteudo
            or "D A D O S" in texto
            or "F L U X O S" in texto
            or "DA BARRA" in texto
            or "PARA BARRA" in texto
            or "NUM." in texto
            or "NOME" in texto
            or texto.lstrip().startswith("X-")
        ):
            continue

        if conteudo[0].isdigit() and num_de_atual is None:
            campos_de = ler_linha(linha, nchars_rlin_de1)
            numero = str(campos_de.get(RLINde1.num_de, "")).strip()
            if numero.isdigit():
                num_de_atual = numero
                kv_de_atual = str(campos_de.get(RLINde1.kv, "")).strip()
                ignorar_complemento = True
            continue

        if ignorar_complemento:
            ignorar_complemento = False
            continue

        if num_de_atual is None:
            continue

        campos_para = ler_linha(linha, nchars_rlin_para)
        if linha_rlin_para_valida(campos_para):
            rlin.append(
                _montar_ramo_rlin(
                    campos_para,
                    num_de_atual,
                    kv_de_atual or "",
                )
            )

    return rbar, rlin, status


# ============================================================
# EXPORTAÇÃO DOS RESULTADOS PARA EXCEL
# ============================================================

_RENAME_RBAR = {
    "caso": "Caso",
    "numero": "Numero",
    "nome": "Nome",
    "tp": "Tipo da Barra",
    "mod": "Tensao (p.u.)",
    "ang": "Angulo (graus)",
    "gmw": "Geracao Ativa (MW)",
    "gmvar": "Geracao Reativa (Mvar)",
    "imw": "Injecao Equivalente (MW)",
    "imvar": "Injecao Equivalente (Mvar)",
    "cmw": "Carga Ativa (MW)",
    "cmvar": "Carga Reativa (Mvar)",
    "ccmw": "Potencia Ativa Elo CC (MW)",
    "ccmvar": "Potencia Reativa Elo CC (Mvar)",
    "smvar": "Shunt (Mvar)",
    "shueq": "Shunt de Linha (Mvar)",
    "mmw": "Motor de Inducao (MW)",
    "mmvar": "Motor de Inducao (Mvar)",
    "est": "Estado Operativo",
}

_RENAME_RLIN = {
    "caso": "Caso",
    "num_de": "Numero Barra DE",
    "kv_de": "Tensao (kV)",
    "num_para": "Numero Barra PARA",
    "nome_para": "Nome Barra PARA",
    "nc": "Numero do Circuito",
    "MVA_NOM": "Capac. Aparente Nominal (MVA)",
    "MVA_EMR": "Capac. Aparente Emergencia (MVA)",
    "MVA_EQP": "Capacidade Equipamento (MVA)",
    "FLUXO_PERC": "Fluxo (%)",
    "flowmw": "Fluxo (MW)",
    "flowmvar": "Fluxo (Mvar)",
    "MVA_Vd": "Fluxo (MVA)",
    "TAP": "TAP (p.u.)",
    "TAPcod": "Codigo TAP",
    "DEFAS": "Defasamento (graus)",
    "TIE": "Tie-Line",
    "lossMW": "Perda Ativa (MW)",
    "lossMvar": "Perda Reativa (Mvar)",
    "vMODopen": "Tensao Circuito Aberto (p.u.)",
    "vANGopen": "Angulo Circuito Aberto (graus)",
}

_COLUNAS_RBAR = [
    "caso", "numero", "nome", "tp", "mod", "ang", "gmw", "gmvar",
    "imw", "imvar", "cmw", "cmvar", "ccmw", "ccmvar", "smvar",
    "shueq", "mmw", "mmvar", "est",
]

_COLUNAS_RLIN = [
    "caso", "num_de", "kv_de", "num_para", "nome_para", "nc",
    "MVA_NOM", "MVA_EMR", "MVA_EQP", "FLUXO_PERC", "flowmw",
    "flowmvar", "MVA_Vd", "TAP", "TAPcod", "DEFAS", "TIE",
    "lossMW", "lossMvar", "vMODopen", "vANGopen",
]


def _dataframe_rbar(rbar_casos: list[dict[str, Any]]) -> pd.DataFrame:
    linhas: list[dict[str, Any]] = []

    for item in rbar_casos:
        caso = item["caso"]
        dados = item.get("dados", {})
        registros = list(dados.values()) if isinstance(dados, dict) else dados

        for registro in registros:
            if not isinstance(registro, dict):
                continue
            linha = {"caso": _extrair_numero_caso(caso)}
            linha.update({nome_chave(k): v for k, v in registro.items()})
            linhas.append(linha)

    dataframe = pd.DataFrame(linhas)
    if dataframe.empty:
        return pd.DataFrame(columns=[_RENAME_RBAR[c] for c in _COLUNAS_RBAR])

    colunas = [coluna for coluna in _COLUNAS_RBAR if coluna in dataframe.columns]
    return dataframe.loc[:, colunas].rename(columns=_RENAME_RBAR)


def _dataframe_rlin(rlin_casos: list[dict[str, Any]]) -> pd.DataFrame:
    linhas: list[dict[str, Any]] = []

    for item in rlin_casos:
        caso = item["caso"]
        for ramo in item.get("dados", []):
            if not isinstance(ramo, dict):
                continue
            linha = {"caso": _extrair_numero_caso(caso)}
            linha.update(ramo)
            linhas.append(linha)

    dataframe = pd.DataFrame(linhas)
    if dataframe.empty:
        return pd.DataFrame(columns=[_RENAME_RLIN[c] for c in _COLUNAS_RLIN])

    colunas = [coluna for coluna in _COLUNAS_RLIN if coluna in dataframe.columns]
    return dataframe.loc[:, colunas].rename(columns=_RENAME_RLIN)


def _ajustar_planilha(writer: pd.ExcelWriter, aba: str) -> None:
    """Congela o cabeçalho, ativa filtro e ajusta larguras das colunas."""
    planilha = writer.book[aba]
    planilha.freeze_panes = "A2"
    planilha.auto_filter.ref = planilha.dimensions

    for coluna in planilha.columns:
        valores = [str(celula.value or "") for celula in coluna]
        largura = min(45, max(10, max(map(len, valores)) + 2))
        planilha.column_dimensions[coluna[0].column_letter].width = largura


def salvar_resultados_em_excel(
    caminho_arquivo: Path,
    rbar_casos: list[dict[str, Any]],
    rlin_casos: list[dict[str, Any]],
) -> None:
    """Consolida os resultados RBAR e RLIN em um arquivo XLSX."""
    caminho_arquivo = Path(caminho_arquivo)
    caminho_arquivo.parent.mkdir(parents=True, exist_ok=True)

    df_rbar = _dataframe_rbar(rbar_casos)
    df_rlin = _dataframe_rlin(rlin_casos)

    with pd.ExcelWriter(caminho_arquivo, engine="openpyxl") as writer:
        df_rbar.to_excel(writer, sheet_name="RBAR", index=False)
        df_rlin.to_excel(writer, sheet_name="RLIN", index=False)
        _ajustar_planilha(writer, "RBAR")
        _ajustar_planilha(writer, "RLIN")


__all__ = [
    "aplicar_fator_dg_em_dinj",
    "cria_casos",
    "criar_script_mestre",
    "encontrar_secao",
    "executar_anarede",
    "formatar_para_nchars",
    "ler_arquivo_base",
    "ler_relatorios",
    "ler_status_relatorio",
    "salvar_resultados_em_excel",
]
