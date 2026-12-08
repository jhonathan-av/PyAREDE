"""Interface principal do PyAREDE.

Este módulo reúne duas janelas gráficas:

* :class:`AppExecucaoAnarede`, responsável por selecionar e validar os
  arquivos, preparar a execução e coordenar a geração dos resultados;
* :class:`AppAnaliseResultados`, responsável por carregar as planilhas
  consolidadas e produzir análises por barra, circuito ou caso.

O cálculo elétrico não é realizado neste módulo. As rotinas de criação dos
casos, chamada do ANAREDE, leitura dos relatórios RBAR/RLIN e exportação para
Excel são importadas de ``fncs.py``. Os comandos EXLF e RELA são definidos em
``pwf_enums.py``.

Fluxo principal:
    entradas -> validação -> geração dos cenários -> ANAREDE -> relatórios
    -> classificação -> Excel -> gráficos.

Observação de concorrência:
    a execução longa ocorre em uma thread secundária para não bloquear a
    janela. As caixas de diálogo finais são encaminhadas à thread do Tkinter
    por ``after``. Em uma evolução futura, todas as alterações de widgets
    feitas pelo worker também devem ser encaminhadas por ``after``.
"""
# ============================================================
# IMPORTAÇÕES E DEPENDÊNCIAS
# ============================================================
import json
import shutil
import threading
from pathlib import Path

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.scrolledtext import ScrolledText

import pandas as pd
import matplotlib.pyplot as plt

from pwf_enums import EXLF, RELA
from fncs import (
    cria_casos,
    ler_arquivo_base,
    criar_script_mestre,
    executar_anarede,
    ler_relatorios,
# ============================================================
# NOMES DAS ABAS, PREFERÊNCIAS E PALETA VISUAL
# ============================================================
    salvar_resultados_em_excel,
)

ABA_RBAR = "RBAR"
ABA_RLIN = "RLIN"
PREFS_FILE = Path.home() / ".pyarede_prefs.json"

# ============================================================
# TEMA CLARO TIPO WINDOWS AERO (compacto)
# ============================================================
BG = "#eaf1fb"
PANEL = "#f7fbff"
PANEL_2 = "#edf4fc"
HEADER = "#dbeaf9"
TEXT = "#1f2937"
MUTED = "#5f6b7a"
ACCENT = "#4f8fce"
ACCENT_DARK = "#3d79b4"
# ============================================================
# RÓTULOS APRESENTADOS AO USUÁRIO
# ============================================================
BORDER = "#b9cde2"
ENTRY_BG = "#ffffff"
TREE_BG = "#ffffff"
TREE_HEAD = "#dbe8f6"

DISPLAY_RBAR = {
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

DISPLAY_RLIN = {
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
# ============================================================
# ALIASES PARA NORMALIZAÇÃO DAS COLUNAS DO EXCEL
# ============================================================
    "lossMvar": "Perda Reativa (Mvar)",
    "vMODopen": "Tensao Circuito Aberto (p.u.)",
    "vANGopen": "Angulo Circuito Aberto (p.u.)",
}

MAPA_COLUNAS_RBAR = {
    "caso": ["caso", "Caso"],
    "numero": ["numero", "Numero"],
    "nome": ["nome", "Nome"],
    "tp": ["tp", "Tipo da Barra"],
    "mod": ["mod", "Tensao (p.u.)"],
    "ang": ["ang", "Angulo (graus)"],
    "gmw": ["gmw", "Geracao Ativa (MW)", "Geração Ativa (MW)", "Geraçao Ativa (MW)"],
    "gmvar": ["gmvar", "Geracao Reativa (Mvar)", "Geração Reativa (Mvar)", "Geraçao Reativa (Mvar)"],
    "imw": ["imw", "Injecao Equivalente (MW)", "Injeção Equivalente (MW)"],
    "imvar": ["imvar", "Injecao Equivalente (Mvar)", "Injeção Equivalente (Mvar)"],
    "cmw": ["cmw", "Carga Ativa (MW)"],
    "cmvar": ["cmvar", "Carga Reativa (Mvar)"],
    "ccmw": ["ccmw", "Potencia Ativa Elo CC (MW)", "Potencia Ativa Elo DC (MW)"],
    "ccmvar": ["ccmvar", "Potencia Reativa Elo CC (Mvar)", "Potencia Reativa Elo DC (Mvar)"],
    "smvar": ["smvar", "Shunt (Mvar)"],
    "shueq": ["shueq", "Shunt de Linha (Mvar)"],
    "mmw": ["mmw", "Motor de Inducao (MW)", "Motor de Indução (MW)"],
    "mmvar": ["mmvar", "Motor de Inducao (Mvar)", "Motor de Indução (Mvar)"],
    "est": ["est", "Estado Operativo"],
}

MAPA_COLUNAS_RLIN = {
    "caso": ["caso", "Caso"],
    "num_de": ["num_de", "Numero Barra DE"],
    "kv_de": ["kv_de", "Tensao (kV)"],
    "num_para": ["num_para", "Numero Barra PARA"],
    "nome_para": ["nome_para", "Nome Barra PARA"],
    "nc": ["nc", "Numero do Circuito"],
    "MVA_NOM": ["MVA_NOM", "Capac. Aparente Nominal (MVA)"],
    "MVA_EMR": ["MVA_EMR", "Capac. Aparente Emergencia (MVA)"],
    "MVA_EQP": ["MVA_EQP", "Capacidade Equipamento (MVA)"],
    "FLUXO_PERC": ["FLUXO_PERC", "Fluxo (%)"],
    "flowmw": ["flowmw", "Fluxo (MW)"],
    "flowmvar": ["flowmvar", "Fluxo (Mvar)"],
    "MVA_Vd": ["MVA_Vd", "Fluxo (MVA)"],
    "TAP": ["TAP", "TAP (p.u.)"],
    "TAPcod": ["TAPcod", "Codigo TAP"],
    "DEFAS": ["DEFAS", "Defasamento (graus)"],
    "TIE": ["TIE", "Tie-Line"],
    "lossMW": ["lossMW", "Perda Ativa (MW)"],
    "lossMvar": ["lossMvar", "Perda Reativa (Mvar)"],
    "vMODopen": ["vMODopen", "Tensao Circuito Aberto (p.u.)", "Tensao Circuto Aberto (p.u.)"],
    "vANGopen": ["vANGopen", "Angulo Circuito Aberto (p.u.)"],
}


# ============================================================
# LEITURA, NORMALIZAÇÃO E ORDENAÇÃO DOS DADOS
# ============================================================
def ler_variacoes_coluna_a(arquivo_excel: Path):
    """Lê os fatores da coluna A de uma planilha XLS ou XLSX.
    
    Args:
        arquivo_excel: Caminho da planilha contendo um fator por linha.
    
    Returns:
        Lista de valores ``float`` na ordem em que aparecem na planilha.
    
    Raises:
        FileNotFoundError: Se a planilha não existir.
        ValueError: Se o formato for inválido, a planilha estiver vazia ou não
            contiver valores utilizáveis.
    
    A função aceita vírgula ou ponto como separador decimal."""
    if not arquivo_excel.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {arquivo_excel}")
    sufixo = arquivo_excel.suffix.lower()
    if sufixo == ".xls":
        df = pd.read_excel(arquivo_excel, header=None, engine="xlrd")
    elif sufixo == ".xlsx":
        df = pd.read_excel(arquivo_excel, header=None, engine="openpyxl")
    else:
        raise ValueError("A planilha deve ser .xls ou .xlsx")

    if df.empty or df.shape[1] < 1:
        raise ValueError("A planilha está vazia ou sem coluna A")

    serie = df.iloc[:, 0].dropna()
    valores = []
    for v in serie.tolist():
        if pd.isna(v):
            continue
        if isinstance(v, str):
            txt = v.strip()
            if txt:
                valores.append(float(txt.replace(",", ".")))
        else:
            valores.append(float(v))

    if not valores:
        raise ValueError("Nenhum valor válido encontrado na coluna A")
    return valores


def ordenar_casos(lista_casos):
    """Ordena identificadores de casos, priorizando a ordem numérica.
    
    Valores que podem ser convertidos para inteiro são ordenados numericamente;
    os demais são comparados como texto. O resultado é usado nos eixos dos
    gráficos para evitar ordens lexicográficas como 1, 10, 11, 2."""
    def chave(caso):
        """Produz a chave de ordenação de um caso.
        
        Retorna um inteiro quando possível e, caso contrário, retorna o texto do
        identificador."""
        try:
            return int(str(caso))
        except Exception:
            return str(caso)
    return sorted(lista_casos, key=chave)


def limpar_id(valor):
    """Normaliza identificadores lidos do Excel.
    
    Converte valores para texto, remove espaços e elimina o sufixo ``.0`` que o
    Excel pode acrescentar a números inteiros. Valores ausentes viram string
    vazia."""
    if pd.isna(valor):
        return ""
    txt = str(valor).strip()
    if txt.endswith(".0"):
        txt = txt[:-2]
    return txt


def converter_serie_numerica(serie):
    """Converte uma série do pandas para valores numéricos.
    
    Remove espaços, porcentagens e adapta vírgula decimal. Conteúdos que não
    podem ser convertidos tornam-se ``NaN`` por meio de ``errors="coerce"``."""
    if serie is None:
        return pd.Series(dtype=float)
    s = serie.astype(str).str.strip()
    s = s.replace({"": None, "nan": None, "None": None})
    s = s.str.replace("%", "", regex=False)
    s = s.str.replace(",", ".", regex=False)
    return pd.to_numeric(s, errors="coerce")


def detectar_parametros_numericos(df, colunas_excluir=None):
    """Identifica as colunas que podem ser usadas como parâmetros de gráfico.
    
    Uma coluna é considerada numérica quando possui pelo menos um valor válido
    após a conversão. Colunas de identificação podem ser excluídas explicitamente."""
    colunas_excluir = set(colunas_excluir or [])
    parametros = []
    for col in df.columns:
        if col in colunas_excluir:
            continue
        if converter_serie_numerica(df[col]).notna().sum() > 0:
            parametros.append(col)
    return parametros


def ordenar_barras_dataframe(df, coluna_numero="numero"):
    """Ordena um DataFrame pelo número da barra.
    
    Cria temporariamente uma coluna numérica auxiliar para que as barras sejam
    ordenadas como 1, 2, 10, e não como 1, 10, 2. A coluna auxiliar é removida
    antes do retorno."""
    df = df.copy()
    df["_ord_num"] = pd.to_numeric(df[coluna_numero], errors="coerce")
    df = df.sort_values(by=["_ord_num", coluna_numero], na_position="last")
    return df.drop(columns=["_ord_num"], errors="ignore")


def renomear_colunas_por_mapa(df, mapa_aliases):
    """Normaliza nomes de colunas com base em uma lista de aliases.
    
    Para cada nome interno, utiliza o primeiro alias encontrado no DataFrame.
    Isso permite carregar planilhas geradas por versões com e sem acentuação."""
    if df is None or df.empty:
        return df
    rename_dict = {}
    for nome_interno, aliases in mapa_aliases.items():
        for alias in aliases:
            if alias in df.columns:
                rename_dict[alias] = nome_interno
                break
    return df.rename(columns=rename_dict)


def normalizar_dataframe_rbar(df):
    """Converte os cabeçalhos da aba RBAR para os nomes internos do programa."""
    return renomear_colunas_por_mapa(df, MAPA_COLUNAS_RBAR) if df is not None and not df.empty else df


def normalizar_dataframe_rlin(df):
    """Converte os cabeçalhos da aba RLIN para os nomes internos do programa."""
    return renomear_colunas_por_mapa(df, MAPA_COLUNAS_RLIN) if df is not None and not df.empty else df


def nome_exibicao_parametro(coluna, aba):
    """Retorna o rótulo amigável de uma coluna RBAR ou RLIN."""
    return DISPLAY_RBAR.get(coluna, coluna) if aba == ABA_RBAR else DISPLAY_RLIN.get(coluna, coluna)


def descrever_tipo_barra(valor):
    """Traduz o código numérico do tipo de barra para uma descrição legível."""
    valor = limpar_id(valor)
    return {"0": "0 - PQ", "1": "1 - PV", "2": "2 - Referência", "3": "3 - PQ VLIM"}.get(valor, valor if valor else "")


def circuito_valido(valor):
    """Verifica se o identificador do circuito é um número inteiro válido."""
    return limpar_id(valor).isdigit()


# ============================================================
# FORMATAÇÃO E CONFIGURAÇÃO DOS GRÁFICOS
# ============================================================
def formatar_valor_plot(v):
    """Formata um valor para anotação nos gráficos.
    
    Usa vírgula decimal e ajusta a quantidade de casas conforme a magnitude."""
    if pd.isna(v):
        return ""
    try:
        v = float(v)
    except Exception:
        return str(v)
    if abs(v) >= 1000:
        return f"{v:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if abs(v) >= 100:
        return f"{v:.1f}".replace(".", ",")
    if abs(v) >= 10:
        return f"{v:.2f}".replace(".", ",")
    return f"{v:.3f}".replace(".", ",")


def configurar_estilo_grafico(ax, titulo, xlabel, ylabel):
    """Aplica o padrão visual comum aos gráficos do PyAREDE.
    
    Configura título, eixos, grade horizontal, margens, fontes e visibilidade das
    bordas superior e direita."""
    ax.set_title(titulo, fontsize=10, pad=8)
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    ax.set_axisbelow(True)
    ax.grid(True, axis="y", linestyle=":", linewidth=0.7, alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="x", labelsize=7)
    ax.tick_params(axis="y", labelsize=7)
    ax.margins(x=0.02, y=0.10)


def anotar_pontos(ax, xs, ys, deslocamento=5, fontsize=7):
    """Escreve o valor de cada ponto acima do marcador correspondente."""
    for x, y in zip(xs, ys):
        if pd.isna(y):
            continue
        ax.annotate(formatar_valor_plot(y), (x, y), textcoords="offset points", xytext=(0, deslocamento), ha="center", fontsize=fontsize)


def tamanho_figura_compacto(n_pontos, base_largura=7.2, base_altura=3.8):
    """Calcula o tamanho da figura de acordo com a quantidade de pontos."""
    largura = base_largura if n_pontos <= 18 else min(10.5, base_largura + (n_pontos - 18) * 0.10)
    return (largura, base_altura)


# ============================================================
# CONFIGURAÇÃO VISUAL DO TKINTER/TTK
# ============================================================
def configurar_estilo(root):
    """Configura o tema visual ttk usado nas janelas do PyAREDE.
    
    A função define cores, fontes, estados de botões, abas, tabelas e barra de
    progresso. Se o tema ``clam`` não estiver disponível, mantém o tema atual."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    root.configure(bg=BG)
    style.configure("TFrame", background=BG)
    style.configure("Aero.TFrame", background=PANEL)
    style.configure("AeroHeader.TFrame", background=HEADER)
    style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 9))
    style.configure("Panel.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 9))
    style.configure("Header.TLabel", background=HEADER, foreground=TEXT, font=("Segoe UI", 9, "bold"))
    style.configure("Muted.TLabel", background=PANEL, foreground=MUTED, font=("Segoe UI", 8))
    style.configure("TLabelframe", background=BG, foreground=TEXT, bordercolor=BORDER, relief="solid")
    style.configure("TLabelframe.Label", background=BG, foreground=TEXT, font=("Segoe UI", 9, "bold"))
    style.configure("TButton", font=("Segoe UI", 9), padding=(6, 3), background=PANEL_2, foreground=TEXT)
    style.map("TButton", background=[("active", "#f4f9fe"), ("pressed", "#d6e8f8")])
    style.configure("Primary.TButton", font=("Segoe UI", 9, "bold"), padding=(8, 4), background=ACCENT, foreground="#ffffff")
    style.map("Primary.TButton", background=[("active", ACCENT_DARK), ("pressed", ACCENT_DARK), ("disabled", BORDER)], foreground=[("disabled", MUTED)])
    style.configure("TCombobox", fieldbackground=ENTRY_BG, background=ENTRY_BG, foreground=TEXT, arrowcolor=TEXT, padding=2)
    style.configure("TEntry", fieldbackground=ENTRY_BG, foreground=TEXT, padding=3)
    style.configure("TCheckbutton", background=BG, foreground=TEXT, font=("Segoe UI", 9))
    style.map("TCheckbutton", background=[("active", BG)], foreground=[("active", TEXT)])
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", background=PANEL_2, foreground=TEXT, padding=(9, 4), font=("Segoe UI", 9))
    style.map("TNotebook.Tab", background=[("selected", HEADER), ("active", "#e6f1fb")], foreground=[("selected", TEXT)])
    style.configure("Treeview", rowheight=22, font=("Segoe UI", 8), background=TREE_BG, fieldbackground=TREE_BG, foreground=TEXT, bordercolor=BORDER)
    style.configure("Treeview.Heading", font=("Segoe UI", 8, "bold"), background=TREE_HEAD, foreground=TEXT)
    style.map("Treeview", background=[("selected", "#c3ddf4")], foreground=[("selected", TEXT)])
    style.configure("Aero.Horizontal.TProgressbar", troughcolor="#e7eef8", background=ACCENT, bordercolor="#d7e3f1", lightcolor=ACCENT, darkcolor=ACCENT, thickness=10)


# ============================================================
# JANELA DE ANÁLISE DOS RESULTADOS
# ============================================================
class AppAnaliseResultados(tk.Toplevel):
    """Janela secundária para exploração dos resultados consolidados.
    
    A classe carrega as abas RBAR e RLIN, normaliza cabeçalhos, preenche seletores
    de barras e circuitos e fornece três modalidades de gráfico: por barra, por
    circuito e por caso."""
    def __init__(self, master, arquivo_resultados: Path, arquivo_resumo: Path | None = None):
        """Inicializa a janela de análise e carrega os arquivos informados.
        
        Args:
            master: Janela principal do Tkinter.
            arquivo_resultados: Planilha com as abas RBAR e RLIN.
            arquivo_resumo: Planilha opcional com o estado de cada caso."""
        super().__init__(master)
        self.title("PyAREDE - Análise")
        self._auto_size(compact=True)
        configurar_estilo(self)

        self.arquivo_resultados = Path(arquivo_resultados)
        self.arquivo_resumo = Path(arquivo_resumo) if arquivo_resumo else None
        self.df_rbar = pd.DataFrame()
        self.df_rlin = pd.DataFrame()
        self.df_resumo = pd.DataFrame()
        self.parametros_rbar = []
        self.parametros_rlin = []
        self.mapa_barras_rbar = {}
        self.mapa_nomes_barras = {}
        self.mapa_rlin_de = {}
        self.mapa_rlin_para = {}
        self.mapa_param_rbar = {}
        self.mapa_param_rlin = {}

        self._criar_interface()
        self.carregar_dados()

    def _auto_size(self, compact=False):
        """Dimensiona a janela de acordo com a resolução disponível.
        
        O tamanho é limitado por valores mínimos e máximos para manter a interface
        utilizável em telas menores."""
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        width = min(1100, max(940, sw - 80)) if compact else min(1180, max(1000, sw - 60))
        height = min(740, max(620, sh - 80))
        self.geometry(f"{width}x{height}+18+18")
        self.minsize(880, 560)

    def _criar_interface(self):
        """Cria a estrutura visual da janela e suas abas."""
        root = ttk.Frame(self, style="Aero.TFrame", padding=4)
        root.pack(fill="both", expand=True)

        header = ttk.Frame(root, style="AeroHeader.TFrame", padding=6)
        header.pack(fill="x", pady=(0, 4))
        ttk.Label(header, text="📊 Análise de Resultados", style="Header.TLabel").pack(side="left")
        ttk.Label(header, text="Selecione barras, circuitos e parâmetros para visualizar os resultados.", style="Header.TLabel").pack(side="left", padx=12)

        top = ttk.Frame(root, style="Aero.TFrame")
        top.pack(fill="x", pady=(0, 4))
        ttk.Label(top, text="Arquivo:", style="Panel.TLabel").pack(side="left")
        self.entry_arquivo = ttk.Entry(top, width=72)
        self.entry_arquivo.pack(side="left", fill="x", expand=True, padx=4)
        self.entry_arquivo.insert(0, str(self.arquivo_resultados))
        ttk.Button(top, text="🔄 Carregar", command=self.carregar_dados).pack(side="left")

        self.lbl_status = ttk.Label(root, text="", style="Muted.TLabel")
        self.lbl_status.pack(fill="x", pady=(0, 4))

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True)
        self.tab_resumo = ttk.Frame(self.notebook, padding=4)
        self.tab_rbar = ttk.Frame(self.notebook, padding=4)
        self.tab_rlin = ttk.Frame(self.notebook, padding=4)
        self.tab_rbar_caso = ttk.Frame(self.notebook, padding=4)
        self.notebook.add(self.tab_resumo, text="Resumo")
        self.notebook.add(self.tab_rbar, text="RBAR")
        self.notebook.add(self.tab_rlin, text="RLIN")
        self.notebook.add(self.tab_rbar_caso, text="RBAR por Caso")

        self._criar_tab_resumo()
        self._criar_tab_rbar()
        self._criar_tab_rlin()
        self._criar_tab_rbar_caso()

    def _criar_tab_resumo(self):
        """Cria a tabela que apresenta o estado de processamento de cada caso."""
        cols = ("caso", "status", "msg", "incluido_no_excel")
        self.tree_resumo = ttk.Treeview(self.tab_resumo, columns=cols, show="headings")
        for c, t, w in [
            ("caso", "Caso", 110), ("status", "Status", 120), ("msg", "Mensagem", 540), ("incluido_no_excel", "No Excel", 95)
        ]:
            self.tree_resumo.heading(c, text=t)
            self.tree_resumo.column(c, width=w, anchor="w")
        self.tree_resumo.pack(fill="both", expand=True)

    def _criar_tab_rbar(self):
        """Cria os controles da análise de uma barra ao longo dos casos."""
        f = ttk.LabelFrame(self.tab_rbar, text="📶 RBAR - Barra ao longo dos casos", padding=4)
        f.pack(fill="x")
        ttk.Label(f, text="Selecione a barra e o parâmetro desejado.", style="Muted.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 4))
        ttk.Label(f, text="Barra:").grid(row=1, column=0, sticky="w")
        self.combo_rbar_barra = ttk.Combobox(f, state="readonly", width=34)
        self.combo_rbar_barra.grid(row=1, column=1, sticky="w", padx=4, pady=2)
        self.combo_rbar_barra.bind("<<ComboboxSelected>>", self.atualizar_tipo_barra_rbar)
        ttk.Label(f, text="Tipo:").grid(row=1, column=2, sticky="w")
        self.var_tipo_barra_rbar = tk.StringVar()
        ttk.Entry(f, textvariable=self.var_tipo_barra_rbar, width=20, state="readonly").grid(row=1, column=3, sticky="w", padx=4)
        ttk.Label(f, text="Parâmetro:").grid(row=2, column=0, sticky="w")
        self.combo_rbar_param = ttk.Combobox(f, state="readonly", width=34)
        self.combo_rbar_param.grid(row=2, column=1, sticky="w", padx=4, pady=2)
        ttk.Button(f, text="📈 Plotar", style="Primary.TButton", command=self.gerar_grafico_rbar).grid(row=2, column=3, sticky="e")

    def _criar_tab_rlin(self):
        """Cria os controles da análise de um circuito ao longo dos casos."""
        f = ttk.LabelFrame(self.tab_rlin, text="🔌 RLIN - Circuito ao longo dos casos", padding=4)
        f.pack(fill="x")
        ttk.Label(f, text="Escolha a barra DE, o circuito e o parâmetro.", style="Muted.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        ttk.Label(f, text="Barra DE:").grid(row=1, column=0, sticky="w")
        self.combo_rlin_de = ttk.Combobox(f, state="readonly", width=32)
        self.combo_rlin_de.grid(row=1, column=1, sticky="w", padx=4, pady=2)
        self.combo_rlin_de.bind("<<ComboboxSelected>>", self.atualizar_rlin_para)
        ttk.Label(f, text="Circuito:").grid(row=2, column=0, sticky="w")
        self.combo_rlin_para = ttk.Combobox(f, state="readonly", width=50)
        self.combo_rlin_para.grid(row=2, column=1, columnspan=2, sticky="w", padx=4, pady=2)
        ttk.Label(f, text="Parâmetro:").grid(row=3, column=0, sticky="w")
        self.combo_rlin_param = ttk.Combobox(f, state="readonly", width=34)
        self.combo_rlin_param.grid(row=3, column=1, sticky="w", padx=4, pady=2)
        ttk.Button(f, text="📈 Plotar", style="Primary.TButton", command=self.gerar_grafico_rlin).grid(row=3, column=2, sticky="e")

    def _criar_tab_rbar_caso(self):
        """Cria os controles da análise de todas as barras em um único caso."""
        f = ttk.LabelFrame(self.tab_rbar_caso, text="🗂️ RBAR por Caso", padding=4)
        f.pack(fill="x")
        ttk.Label(f, text="Selecione um caso e o parâmetro para visualizar todas as barras.", style="Muted.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        ttk.Label(f, text="Caso:").grid(row=1, column=0, sticky="w")
        self.combo_rbar_caso_caso = ttk.Combobox(f, state="readonly", width=18)
        self.combo_rbar_caso_caso.grid(row=1, column=1, sticky="w", padx=4, pady=2)
        ttk.Label(f, text="Parâmetro:").grid(row=2, column=0, sticky="w")
        self.combo_rbar_caso_param = ttk.Combobox(f, state="readonly", width=34)
        self.combo_rbar_caso_param.grid(row=2, column=1, sticky="w", padx=4, pady=2)
        ttk.Button(f, text="📈 Plotar", style="Primary.TButton", command=self.gerar_grafico_rbar_por_caso).grid(row=2, column=2, sticky="e")

    def carregar_dados(self):
        """Carrega, normaliza e indexa os resultados RBAR e RLIN.
        
        A função lê as duas abas do Excel, carrega opcionalmente o resumo da execução,
        normaliza identificadores, detecta parâmetros numéricos e preenche os
        Comboboxes usados nas análises."""
        caminho = Path(self.entry_arquivo.get().strip())
        if not caminho.exists():
            messagebox.showerror("Erro", f"Arquivo não encontrado:\n{caminho}")
            return
        try:
            df_rbar = pd.read_excel(caminho, sheet_name=ABA_RBAR, engine="openpyxl")
            df_rlin = pd.read_excel(caminho, sheet_name=ABA_RLIN, engine="openpyxl")
        except Exception as e:
            messagebox.showerror("Erro ao ler Excel", str(e))
            return
        df_rbar = normalizar_dataframe_rbar(df_rbar)
        df_rlin = normalizar_dataframe_rlin(df_rlin)

        self.tree_resumo.delete(*self.tree_resumo.get_children())
        if self.arquivo_resumo and self.arquivo_resumo.exists():
            try:
                self.df_resumo = pd.read_excel(self.arquivo_resumo, engine="openpyxl")
                for _, row in self.df_resumo.iterrows():
                    self.tree_resumo.insert("", "end", values=(row.get("caso", ""), row.get("status", ""), row.get("msg", ""), row.get("incluido_no_excel", "")))
            except Exception:
                pass

        if not df_rbar.empty:
            df_rbar["caso"] = df_rbar["caso"].astype(str).str.split("_").str[-1].astype(int)
            df_rbar["numero"] = df_rbar["numero"].apply(limpar_id)
            df_rbar["nome"] = df_rbar["nome"].fillna("").astype(str).str.strip() if "nome" in df_rbar.columns else ""
            df_rbar["tp"] = df_rbar["tp"].apply(limpar_id) if "tp" in df_rbar.columns else ""
            self.mapa_nomes_barras = (
                df_rbar[["numero", "nome"]].drop_duplicates(subset=["numero"])\
                .assign(numero=lambda d: d["numero"].apply(limpar_id), nome=lambda d: d["nome"].fillna("").astype(str).str.strip())\
                .set_index("numero")["nome"].to_dict()
            )
            self.parametros_rbar = detectar_parametros_numericos(df_rbar, {"caso", "numero", "nome", "tp", "est"})
            self.mapa_param_rbar = {nome_exibicao_parametro(p, ABA_RBAR): p for p in self.parametros_rbar}
            barras = ordenar_barras_dataframe(df_rbar[["numero", "nome"]].drop_duplicates(), "numero")
            self.mapa_barras_rbar = {}
            opcoes = []
            for _, row in barras.iterrows():
                numero = limpar_id(row["numero"])
                nome = str(row["nome"]).strip()
                texto = f"{numero} - {nome}" if nome else numero
                self.mapa_barras_rbar[texto] = numero
                opcoes.append(texto)
            self.combo_rbar_barra["values"] = opcoes
            if opcoes:
                self.combo_rbar_barra.current(0)
                self.atualizar_tipo_barra_rbar()
            vals = list(self.mapa_param_rbar.keys())
            self.combo_rbar_param["values"] = vals
            if vals:
                self.combo_rbar_param.set(nome_exibicao_parametro("mod", ABA_RBAR) if "mod" in self.parametros_rbar else vals[0])
            casos = ordenar_casos(df_rbar["caso"].dropna().astype(str).unique().tolist())
            self.combo_rbar_caso_caso["values"] = casos
            if casos:
                self.combo_rbar_caso_caso.current(0)
            self.combo_rbar_caso_param["values"] = vals
            if vals:
                self.combo_rbar_caso_param.set(nome_exibicao_parametro("mod", ABA_RBAR) if "mod" in self.parametros_rbar else vals[0])

        if not df_rlin.empty:
            df_rlin["caso"] = df_rlin["caso"].astype(str).str.split("_").str[-1].astype(int)
            df_rlin["num_de"] = df_rlin["num_de"].apply(limpar_id)
            df_rlin["num_para"] = df_rlin["num_para"].apply(limpar_id)
            df_rlin["kv_de"] = df_rlin["kv_de"].apply(limpar_id)
            df_rlin["nome_para"] = df_rlin["nome_para"].fillna("").astype(str).str.strip() if "nome_para" in df_rlin.columns else ""
            df_rlin["nc"] = df_rlin["nc"].apply(limpar_id) if "nc" in df_rlin.columns else ""
            self.parametros_rlin = detectar_parametros_numericos(df_rlin, {"caso", "num_de", "kv_de", "num_para", "nome_para", "nc"})
            self.mapa_param_rlin = {nome_exibicao_parametro(p, ABA_RLIN): p for p in self.parametros_rlin}
            vals = list(self.mapa_param_rlin.keys())
            self.combo_rlin_param["values"] = vals
            if vals:
                if "FLUXO_PERC" in self.parametros_rlin:
                    self.combo_rlin_param.set(nome_exibicao_parametro("FLUXO_PERC", ABA_RLIN))
                elif "flowmw" in self.parametros_rlin:
                    self.combo_rlin_param.set(nome_exibicao_parametro("flowmw", ABA_RLIN))
                else:
                    self.combo_rlin_param.current(0)
            self.df_rlin = df_rlin
            self.atualizar_rlin_de()
        else:
            self.df_rlin = df_rlin

        self.df_rbar = df_rbar
        self.lbl_status.config(text=f"RBAR: {len(self.df_rbar)} linhas | RLIN: {len(self.df_rlin)} linhas")

    def atualizar_tipo_barra_rbar(self, event=None):
        """Atualiza a descrição do tipo da barra selecionada no RBAR."""
        if self.df_rbar is None or self.df_rbar.empty:
            self.var_tipo_barra_rbar.set("")
            return
        barra_exibida = self.combo_rbar_barra.get().strip()
        if not barra_exibida:
            self.var_tipo_barra_rbar.set("")
            return
        numero = self.mapa_barras_rbar.get(barra_exibida, barra_exibida)
        df = self.df_rbar[self.df_rbar["numero"] == numero].copy()
        if df.empty or "tp" not in df.columns:
            self.var_tipo_barra_rbar.set("")
            return
        self.var_tipo_barra_rbar.set(descrever_tipo_barra(df["tp"].iloc[0]))

    def atualizar_rlin_de(self):
        """Preenche o seletor de barras DE disponíveis no RLIN."""
        if self.df_rlin is None or self.df_rlin.empty:
            return
        base = ordenar_barras_dataframe(self.df_rlin[["num_de"]].drop_duplicates(), "num_de")
        self.mapa_rlin_de = {}
        opcoes = []
        for _, row in base.iterrows():
            num_de = limpar_id(row["num_de"])
            nome_de = self.mapa_nomes_barras.get(num_de, "").strip()
            texto = f"{num_de} - {nome_de}" if nome_de else num_de
            self.mapa_rlin_de[texto] = num_de
            opcoes.append(texto)
        self.combo_rlin_de["values"] = opcoes
        if opcoes:
            self.combo_rlin_de.current(0)
            self.atualizar_rlin_para()

    def atualizar_rlin_para(self, event=None):
        """Preenche os circuitos ligados à barra DE selecionada."""
        if self.df_rlin is None or self.df_rlin.empty:
            return
        de_exibido = self.combo_rlin_de.get().strip()
        if not de_exibido:
            self.combo_rlin_para["values"] = []
            self.combo_rlin_para.set("")
            return
        valor_de = self.mapa_rlin_de.get(de_exibido, de_exibido)
        base = self.df_rlin[self.df_rlin["num_de"] == valor_de].copy()
        if base.empty:
            self.combo_rlin_para["values"] = []
            return
        base["nc"] = base["nc"].apply(limpar_id)
        base = base[base["nc"].apply(circuito_valido)]
        base = ordenar_barras_dataframe(base[["num_para", "nome_para", "nc"]].drop_duplicates(), "num_para")
        self.mapa_rlin_para = {}
        opcoes = []
        for _, row in base.iterrows():
            num_para = limpar_id(row["num_para"])
            nome_para = str(row["nome_para"]).strip()
            nc = limpar_id(row["nc"])
            texto_base = f"{num_para} - {nome_para}" if nome_para else num_para
            texto = f"{texto_base} | circuito {nc}"
            self.mapa_rlin_para[texto] = {"num_para": num_para, "nc": nc}
            opcoes.append(texto)
        self.combo_rlin_para["values"] = opcoes
        if opcoes:
            self.combo_rlin_para.current(0)

    def gerar_grafico_rbar(self):
        """Plota um parâmetro de uma barra ao longo dos casos.
        
        Filtra a barra selecionada, converte a variável para número, ordena os casos e
        produz um gráfico de linha com os valores anotados."""
        if self.df_rbar is None or self.df_rbar.empty:
            messagebox.showwarning("Aviso", "Não há dados RBAR carregados.")
            return
        barra_exibida = self.combo_rbar_barra.get().strip()
        parametro_exibido = self.combo_rbar_param.get().strip()
        if not barra_exibida or not parametro_exibido:
            messagebox.showwarning("Aviso", "Selecione barra e parâmetro.")
            return
        parametro = self.mapa_param_rbar.get(parametro_exibido, parametro_exibido)
        numero_barra = self.mapa_barras_rbar.get(barra_exibida, barra_exibida)
        df = self.df_rbar[self.df_rbar["numero"] == numero_barra].copy()
        df[parametro] = converter_serie_numerica(df[parametro])
        df = df.dropna(subset=[parametro])
        if df.empty:
            messagebox.showwarning("Aviso", "Sem valores numéricos para o parâmetro selecionado.")
            return
        ordem = ordenar_casos(df["caso"].unique().tolist())
        df["caso"] = pd.Categorical(df["caso"], categories=ordem, ordered=True)
        df = df.sort_values("caso")
        nome_barra = str(df["nome"].iloc[0]).strip() if "nome" in df.columns and not df.empty else ""
        titulo = f"RBAR | Barra {numero_barra}" + (f" - {nome_barra}" if nome_barra else "") + f" | {parametro_exibido}"
        x_labels = df["caso"].astype(str).tolist()
        y_vals = df[parametro].tolist()
        x_pos = list(range(len(x_labels)))
        fig, ax = plt.subplots(figsize=tamanho_figura_compacto(len(x_labels)))
        ax.plot(x_pos, y_vals, color="#2563eb", marker="o", markersize=4.2, linewidth=1.5)
        configurar_estilo_grafico(ax, titulo, "Casos", parametro_exibido)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(x_labels, rotation=40, ha="right")
        anotar_pontos(ax, x_pos, y_vals)
        plt.tight_layout(); plt.show()

    def gerar_grafico_rlin(self):
        """Plota um parâmetro de um circuito ao longo dos casos.
        
        O circuito é identificado pelo conjunto barra DE, barra PARA e número do
        circuito em paralelo."""
        if self.df_rlin is None or self.df_rlin.empty:
            messagebox.showwarning("Aviso", "Não há dados RLIN carregados.")
            return
        de_exibido = self.combo_rlin_de.get().strip()
        para_exibido = self.combo_rlin_para.get().strip()
        parametro_exibido = self.combo_rlin_param.get().strip()
        if not de_exibido or not para_exibido or not parametro_exibido:
            messagebox.showwarning("Aviso", "Selecione DE, circuito e parâmetro.")
            return
        parametro = self.mapa_param_rlin.get(parametro_exibido, parametro_exibido)
        valor_de = self.mapa_rlin_de.get(de_exibido, de_exibido)
        info_para = self.mapa_rlin_para.get(para_exibido)
        if not info_para:
            messagebox.showwarning("Aviso", "Circuito inválido.")
            return
        valor_para = limpar_id(info_para.get("num_para", ""))
        valor_nc = limpar_id(info_para.get("nc", ""))
        if not circuito_valido(valor_nc):
            messagebox.showwarning("Aviso", "Circuito inválido.")
            return
        df = self.df_rlin[(self.df_rlin["num_de"] == valor_de) & (self.df_rlin["num_para"] == valor_para)].copy()
        if df.empty:
            messagebox.showwarning("Aviso", "Nenhum dado encontrado.")
            return
        df["nc"] = df["nc"].apply(limpar_id)
        df = df[df["nc"] == valor_nc]
        df[parametro] = converter_serie_numerica(df[parametro])
        df = df.dropna(subset=[parametro])
        if df.empty:
            messagebox.showwarning("Aviso", "Sem valores numéricos para o parâmetro selecionado.")
            return
        ordem = ordenar_casos(df["caso"].unique().tolist())
        df["caso"] = pd.Categorical(df["caso"], categories=ordem, ordered=True)
        df = df.sort_values("caso")
        titulo = f"RLIN | DE {valor_de} PARA {valor_para} circ {valor_nc} | {parametro_exibido}"
        x_labels = df["caso"].astype(str).tolist()
        y_vals = df[parametro].tolist()
        x_pos = list(range(len(x_labels)))
        fig, ax = plt.subplots(figsize=tamanho_figura_compacto(len(x_labels)))
        ax.plot(x_pos, y_vals, color="#7c3aed", marker="o", markersize=4.2, linewidth=1.5)
        configurar_estilo_grafico(ax, titulo, "Casos", parametro_exibido)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(x_labels, rotation=40, ha="right")
        anotar_pontos(ax, x_pos, y_vals)
        plt.tight_layout(); plt.show()

    def gerar_grafico_rbar_por_caso(self):
        """Plota um parâmetro de todas as barras em um único caso."""
        if self.df_rbar is None or self.df_rbar.empty:
            messagebox.showwarning("Aviso", "Não há dados RBAR carregados.")
            return
        caso = self.combo_rbar_caso_caso.get().strip()
        parametro_exibido = self.combo_rbar_caso_param.get().strip()
        if not caso or not parametro_exibido:
            messagebox.showwarning("Aviso", "Selecione caso e parâmetro.")
            return
        parametro = self.mapa_param_rbar.get(parametro_exibido, parametro_exibido)
        df = self.df_rbar[self.df_rbar["caso"] == int(caso)].copy()
        df[parametro] = converter_serie_numerica(df[parametro])
        df = df.dropna(subset=[parametro])
        if df.empty:
            messagebox.showwarning("Aviso", "Sem valores numéricos para o parâmetro selecionado.")
            return
        if "nome" not in df.columns:
            df["nome"] = ""
        df = ordenar_barras_dataframe(df, "numero")
        df["barra_label"] = df.apply(lambda row: f"{row['numero']} - {str(row['nome']).strip()}" if str(row['nome']).strip() else str(row['numero']), axis=1)
        x_labels = df["barra_label"].tolist()
        y_vals = df[parametro].tolist()
        x_pos = list(range(len(x_labels)))
        fig, ax = plt.subplots(figsize=(min(12, 7.0 + len(x_labels) * 0.16), 4.0 if len(x_labels) <= 18 else 4.6))
        ax.plot(x_pos, y_vals, color="#2563eb", marker="o", markersize=3.8, linewidth=1.4)
        configurar_estilo_grafico(ax, f"RBAR | Caso {caso} | {parametro_exibido}", "Barras", parametro_exibido)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(x_labels, rotation=90, ha="center")
        anotar_pontos(ax, x_pos, y_vals, deslocamento=4, fontsize=6 if len(x_labels) > 25 else 7)
        plt.tight_layout(); plt.show()


# ============================================================
# JANELA PRINCIPAL E COORDENAÇÃO DA EXECUÇÃO
# ============================================================
class AppExecucaoAnarede:
    """Janela principal que coordena a execução automatizada dos casos.
    
    A classe coleta os caminhos e opções do usuário, valida as entradas, inicia o
    processamento em segundo plano, acompanha as etapas e abre a janela de análise
    quando os arquivos finais estão disponíveis."""
    def __init__(self, master):
        """Inicializa a janela principal, as variáveis de estado e as abas.
        
        Args:
            master: Instância principal de ``tk.Tk``."""
        self.master = master
        self.master.title("PyAREDE")
        self._auto_size()
        configurar_estilo(self.master)

        self.executando = False
        self.ultimo_resultado = None
        self.ultimo_resumo = None

        self.var_pwf = tk.StringVar()
        self.var_variacoes = tk.StringVar()
        self.var_anarede = tk.StringVar()
        self.var_saida = tk.StringVar(value=str(Path.cwd()))
        self.var_exlf = tk.StringVar(value="NEWT")
        self.var_rela = tk.StringVar(value="RLIN_RBAR")
        self.var_modo = tk.StringVar(value="Carga")
        self.var_usar_dg = tk.BooleanVar(value=False)
        self.var_curva_dg = tk.StringVar()
        self.var_status = tk.StringVar(value="Pronto")
        self.var_status_detalhe = tk.StringVar(value="Configure os arquivos e execute.")
        self.var_arquivos = tk.StringVar(value="0/4")
        self.var_progresso = tk.StringVar(value="0%")

        self.mapa_modo_variacao = {"Carga": "carga", "Geração": "geracao", "Ambos": "ambos"}

        self._carregar_prefs()
        self._criar_interface()
        self.atualizar_estado_dg()
        self.atualizar_resumo_arquivos()
        self.atualizar_badges()
        self.master.protocol("WM_DELETE_WINDOW", self._on_close)

    def _auto_size(self):
        """Dimensiona a janela de acordo com a resolução disponível.
        
        O tamanho é limitado por valores mínimos e máximos para manter a interface
        utilizável em telas menores."""
        sw = self.master.winfo_screenwidth()
        sh = self.master.winfo_screenheight()
        width = min(980, max(860, sw - 60))
        height = min(760, max(620, sh - 80))
        self.master.geometry(f"{width}x{height}+20+20")
        self.master.minsize(820, 560)
        if sh <= 768:
            self.master.geometry(f"{min(920, width)}x{min(680, height)}+10+10")

    def _carregar_prefs(self):
        """Restaura do JSON as últimas opções utilizadas pelo usuário.
        
        Falhas de leitura são ignoradas para não impedir a abertura da aplicação."""
        try:
            if PREFS_FILE.exists():
                prefs = json.loads(PREFS_FILE.read_text(encoding="utf-8"))
                self.var_pwf.set(prefs.get("arquivo_pwf", ""))
                self.var_variacoes.set(prefs.get("arquivo_variacoes", ""))
                self.var_anarede.set(prefs.get("arquivo_anarede", ""))
                self.var_saida.set(prefs.get("pasta_saida", str(Path.cwd())))
                self.var_exlf.set(prefs.get("exlf", "NEWT"))
                self.var_rela.set(prefs.get("rela", "RLIN_RBAR"))
                self.var_modo.set(prefs.get("modo_exibido", "Carga"))
                self.var_usar_dg.set(bool(prefs.get("usar_dg", False)))
                self.var_curva_dg.set(prefs.get("arquivo_curva_dg", ""))
        except Exception:
            pass

    def _salvar_prefs(self):
        """Grava em JSON os caminhos e parâmetros atualmente selecionados."""
        try:
            prefs = {
                "arquivo_pwf": self.var_pwf.get().strip(),
                "arquivo_variacoes": self.var_variacoes.get().strip(),
                "arquivo_anarede": self.var_anarede.get().strip(),
                "pasta_saida": self.var_saida.get().strip(),
                "exlf": self.var_exlf.get().strip(),
                "rela": self.var_rela.get().strip(),
                "modo_exibido": self.var_modo.get().strip(),
                "usar_dg": bool(self.var_usar_dg.get()),
                "arquivo_curva_dg": self.var_curva_dg.get().strip(),
            }
            PREFS_FILE.write_text(json.dumps(prefs, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _on_close(self):
        """Salva as preferências e encerra a janela principal."""
        self._salvar_prefs()
        self.master.destroy()

    def _criar_interface(self):
        """Cria a estrutura visual da janela e suas abas."""
        root = ttk.Frame(self.master, style="Aero.TFrame", padding=4)
        root.pack(fill="both", expand=True)

        header = ttk.Frame(root, style="AeroHeader.TFrame", padding=6)
        header.pack(fill="x", pady=(0, 4))
        ttk.Label(header, text="⚡ PyAREDE - Execução Automatizada de Casos ANAREDE", style="Header.TLabel").pack(side="left")
        ttk.Label(header, text="Selecione os arquivos, configure os parâmetros e execute a simulação.", style="Header.TLabel").pack(side="left", padx=12)

        status_bar = ttk.Frame(root, style="Aero.TFrame")
        status_bar.pack(fill="x", pady=(0, 4))
        self.lbl_status = tk.Label(status_bar, textvariable=self.var_status, bg=HEADER, fg=TEXT, font=("Segoe UI", 9, "bold"), padx=8, pady=3)
        self.lbl_status.pack(side="left")
        ttk.Label(status_bar, textvariable=self.var_status_detalhe, style="Panel.TLabel").pack(side="left", padx=8)
        ttk.Label(status_bar, textvariable=self.var_arquivos, style="Panel.TLabel").pack(side="right")

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True)
        self.tab_arquivos = ttk.Frame(self.notebook, style="Aero.TFrame", padding=4)
        self.tab_parametros = ttk.Frame(self.notebook, style="Aero.TFrame", padding=4)
        self.tab_dg = ttk.Frame(self.notebook, style="Aero.TFrame", padding=4)
        self.tab_execucao = ttk.Frame(self.notebook, style="Aero.TFrame", padding=4)
        self.notebook.add(self.tab_arquivos, text="📁 Arquivos")
        self.notebook.add(self.tab_parametros, text="⚙️ Parâmetros")
        self.notebook.add(self.tab_dg, text="☀️ Geração Distribuída")
        self.notebook.add(self.tab_execucao, text="🚀 Execução")

        self._criar_tab_arquivos()
        self._criar_tab_parametros()
        self._criar_tab_dg()
        self._criar_tab_execucao()

    def _criar_tab_arquivos(self):
        """Cria a aba de seleção do PWF, curvas, executável e saída."""
        f = ttk.LabelFrame(self.tab_arquivos, text="Arquivos do projeto", padding=4)
        f.pack(fill="x")
        ttk.Label(f, text="Informe o caso base, a curva principal, o executável do ANAREDE e a pasta de saída.", style="Muted.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self._linha_arquivo(f, 1, "Caso (.pwf)", self.var_pwf, self.procurar_pwf)
        self._linha_arquivo(f, 2, "Variações principais", self.var_variacoes, self.procurar_variacoes)
        self._linha_arquivo(f, 3, "ANAREDE.exe", self.var_anarede, self.procurar_anarede)
        self._linha_arquivo(f, 4, "Pasta de saída", self.var_saida, self.procurar_saida, pasta=True)
        f.columnconfigure(1, weight=1)

    def _criar_tab_parametros(self):
        """Cria a aba das opções de variação, EXLF e RELA."""
        f = ttk.LabelFrame(self.tab_parametros, text="Parâmetros de execução", padding=4)
        f.pack(fill="x")
        ttk.Label(f, text="Defina o modo de variação e os conjuntos EXLF/RELA do ANAREDE.", style="Muted.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        ttk.Label(f, text="Modo de variação:").grid(row=1, column=0, sticky="w", pady=2)
        self.combo_modo = ttk.Combobox(f, textvariable=self.var_modo, state="readonly", width=18)
        self.combo_modo["values"] = ["Carga", "Geração", "Ambos"]
        self.combo_modo.grid(row=1, column=1, sticky="w", padx=4)
        self.combo_modo.bind("<<ComboboxSelected>>", lambda e: self.atualizar_badges())
        ttk.Label(f, text="Opção EXLF:").grid(row=2, column=0, sticky="w", pady=2)
        self.combo_exlf = ttk.Combobox(f, textvariable=self.var_exlf, state="readonly", width=22)
        self.combo_exlf["values"] = self.obter_nomes_publicos_enum(EXLF)
        self.combo_exlf.grid(row=2, column=1, sticky="w", padx=4)
        ttk.Label(f, text="Opção RELA:").grid(row=3, column=0, sticky="w", pady=2)
        self.combo_rela = ttk.Combobox(f, textvariable=self.var_rela, state="readonly", width=22)
        self.combo_rela["values"] = self.obter_nomes_publicos_enum(RELA)
        self.combo_rela.grid(row=3, column=1, sticky="w", padx=4)

        summ = ttk.LabelFrame(self.tab_parametros, text="Orientações de uso", padding=4)
        summ.pack(fill="x", pady=(4, 0))
        self.lbl_resumo_modo = ttk.Label(summ, text="", style="Panel.TLabel")
        self.lbl_resumo_modo.pack(anchor="w")
        self.lbl_resumo_rel = ttk.Label(summ, text="", style="Panel.TLabel")
        self.lbl_resumo_rel.pack(anchor="w")
        ttk.Label(summ, text="• Use a curva principal para variar carga, geração ou ambos.", style="Muted.TLabel").pack(anchor="w")
        ttk.Label(summ, text="• Se necessário, ative a curva DG na aba 'Geração Distribuída'.", style="Muted.TLabel").pack(anchor="w")

    def _criar_tab_dg(self):
        """Cria a aba de ativação e seleção da curva de geração distribuída."""
        f = ttk.LabelFrame(self.tab_dg, text="Variação via DINJ", padding=4)
        f.pack(fill="x")
        ttk.Label(f, text="Ative esta opção para aplicar uma curva adicional na seção DINJ (Pinj/Qinj).", style="Muted.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        ttk.Checkbutton(f, text="Aplicar geração distribuída (DINJ)", variable=self.var_usar_dg, command=self.atualizar_estado_dg).grid(row=1, column=0, columnspan=3, sticky="w", pady=2)
        ttk.Label(f, text="Curva DG (.xls/.xlsx):").grid(row=2, column=0, sticky="w", pady=2)
        self.entry_curva_dg = ttk.Entry(f, textvariable=self.var_curva_dg, width=60)
        self.entry_curva_dg.grid(row=2, column=1, sticky="ew", padx=4)
        self.btn_curva_dg = ttk.Button(f, text="📂", width=3, command=self.procurar_curva_dg)
        self.btn_curva_dg.grid(row=2, column=2, padx=2)
        f.columnconfigure(1, weight=1)
        self.lbl_resumo_dg = ttk.Label(self.tab_dg, text="", style="Panel.TLabel")
        self.lbl_resumo_dg.pack(anchor="w", pady=(4, 0))

    def _criar_tab_execucao(self):
        """Cria os botões, a barra de progresso e o log de execução."""
        top = ttk.LabelFrame(self.tab_execucao, text="Execução", padding=4)
        top.pack(fill="x")
        ttk.Label(top, text="Execute os casos e acompanhe o andamento em tempo real no log abaixo.", style="Muted.TLabel").pack(anchor="w", pady=(0, 4))
        bar = ttk.Frame(top, style="Aero.TFrame")
        bar.pack(fill="x")
        self.btn_executar = ttk.Button(bar, text="▶ Executar", style="Primary.TButton", command=self.executar)
        self.btn_executar.pack(side="left", padx=(0, 4))
        self.btn_abrir_analise = ttk.Button(bar, text="📊 Analisar", command=self.abrir_analise, state="disabled")
        self.btn_abrir_analise.pack(side="left", padx=(0, 4))
        ttk.Label(bar, textvariable=self.var_progresso, style="Panel.TLabel").pack(side="left", padx=6)
        self.progress = ttk.Progressbar(bar, mode="determinate", maximum=100, length=250, style="Aero.Horizontal.TProgressbar")
        self.progress.pack(side="left", fill="x", expand=True)

        logbox = ttk.LabelFrame(self.tab_execucao, text="Log da execução", padding=4)
        logbox.pack(fill="both", expand=True, pady=(4, 0))
        self.txt_log = ScrolledText(logbox, wrap="word", font=("Consolas", 9), relief="solid", bd=1, background=ENTRY_BG, foreground=TEXT, insertbackground=TEXT)
        self.txt_log.pack(fill="both", expand=True)

    def _linha_arquivo(self, parent, row, label, variable, comando, pasta=False):
        """Cria uma linha reutilizável de rótulo, campo e botão de procura."""
        ttk.Label(parent, text=label + ":").grid(row=row, column=0, sticky="w", pady=2)
        entry = ttk.Entry(parent, textvariable=variable, width=60)
        entry.grid(row=row, column=1, sticky="ew", padx=4, pady=2)
        entry.bind("<KeyRelease>", lambda e: self.atualizar_resumo_arquivos())
        ttk.Button(parent, text="📂", width=3, command=comando).grid(row=row, column=2, padx=2, pady=2)

    def obter_nomes_publicos_enum(self, enum_cls):
        """Lista os membros públicos, em maiúsculas, de uma enumeração."""
        return [nome for nome in dir(enum_cls) if not nome.startswith("_") and nome.isupper()]

    def log(self, texto):
        """Acrescenta uma mensagem ao log e mantém a última linha visível."""
        self.txt_log.insert("end", texto + "\n")
        self.txt_log.see("end")
        self.master.update_idletasks()

    def set_estado_execucao(self, em_execucao: bool):
        """Alterna a interface entre os estados ocioso e em execução."""
        self.executando = em_execucao
        if em_execucao:
            self.btn_executar.config(state="disabled")
            self.lbl_status.config(bg="#fff1c9")
        else:
            self.btn_executar.config(state="normal")
            self.lbl_status.config(bg=HEADER)
            self.atualizar_badges()

    def set_progresso(self, valor, etapa, detalhe=None):
        """Atualiza percentual, etapa e detalhe apresentados ao usuário."""
        valor = max(0, min(100, int(valor)))
        self.progress["value"] = valor
        self.var_progresso.set(f"{valor}%")
        self.var_status.set(etapa)
        if detalhe:
            self.var_status_detalhe.set(detalhe)

    def atualizar_badges(self):
        """Atualiza os resumos visuais de modo, comandos e DINJ."""
        if self.executando:
            return
        self.var_status.set("Pronto")
        self.var_status_detalhe.set("Configure os arquivos e execute.")
        self.lbl_resumo_modo.config(text=f"Modo selecionado: {self.var_modo.get().strip()}")
        self.lbl_resumo_rel.config(text=f"EXLF: {self.var_exlf.get().strip()}   |   RELA: {self.var_rela.get().strip()}")
        self.lbl_resumo_dg.config(text=f"Geração distribuída (DINJ): {'Ativada' if self.var_usar_dg.get() else 'Desativada'}")

    def atualizar_resumo_arquivos(self):
        """Conta os campos preenchidos, salva preferências e atualiza o resumo."""
        preenchidos = 0
        campos = [self.var_pwf, self.var_variacoes, self.var_anarede, self.var_saida]
        for var in campos:
            if var.get().strip():
                preenchidos += 1
        total = 4
        if self.var_usar_dg.get():
            total = 5
            if self.var_curva_dg.get().strip():
                preenchidos += 1
        self.var_arquivos.set(f"Arquivos preenchidos: {preenchidos}/{total}")
        self._salvar_prefs()
        self.atualizar_badges()

    def atualizar_estado_dg(self):
        """Habilita ou desabilita os controles da curva DINJ."""
        estado = "normal" if self.var_usar_dg.get() else "disabled"
        self.entry_curva_dg.config(state=estado)
        self.btn_curva_dg.config(state=estado)
        self.atualizar_resumo_arquivos()

    def procurar_pwf(self):
        """Abre o seletor de arquivo para escolher o caso-base PWF."""
        arquivo = filedialog.askopenfilename(title="Selecionar arquivo .pwf", filetypes=[("Arquivos PWF", "*.pwf"), ("Todos", "*.*")])
        if arquivo:
            self.var_pwf.set(arquivo)
            self.atualizar_resumo_arquivos()

    def procurar_variacoes(self):
        """Abre o seletor da curva principal em XLS ou XLSX."""
        arquivo = filedialog.askopenfilename(title="Selecionar planilha de variações", filetypes=[("Excel", "*.xls *.xlsx"), ("Todos", "*.*")])
        if arquivo:
            self.var_variacoes.set(arquivo)
            self.atualizar_resumo_arquivos()

    def procurar_curva_dg(self):
        """Abre o seletor da curva opcional de geração distribuída."""
        arquivo = filedialog.askopenfilename(title="Selecionar curva DG", filetypes=[("Excel", "*.xls *.xlsx"), ("Todos", "*.*")])
        if arquivo:
            self.var_curva_dg.set(arquivo)
            self.atualizar_resumo_arquivos()

    def procurar_anarede(self):
        """Abre o seletor do executável do ANAREDE."""
        arquivo = filedialog.askopenfilename(title="Selecionar ANAREDE.exe", filetypes=[("Executável", "*.exe"), ("Todos", "*.*")])
        if arquivo:
            self.var_anarede.set(arquivo)
            self.atualizar_resumo_arquivos()

    def procurar_saida(self):
        """Abre o seletor do diretório de saída."""
        pasta = filedialog.askdirectory(title="Selecionar pasta de saída")
        if pasta:
            self.var_saida.set(pasta)
            self.atualizar_resumo_arquivos()

    def abrir_analise(self):
        """Abre a janela de análise quando o último resultado existe."""
        if not self.ultimo_resultado or not Path(self.ultimo_resultado).exists():
            messagebox.showwarning("Aviso", "Nenhum resultado disponível.")
            return
        AppAnaliseResultados(self.master, Path(self.ultimo_resultado), Path(self.ultimo_resumo) if self.ultimo_resumo else None)

    def validar_entradas(self):
        """Valida todos os caminhos e parâmetros antes da execução.
        
        Returns:
            Dicionário normalizado com objetos ``Path``, comandos EXLF/RELA, modo de
            variação e configuração de geração distribuída.
        
        Raises:
            FileNotFoundError: Quando um arquivo obrigatório não existe.
            ValueError: Quando uma extensão ou opção é inválida."""
        arquivo_pwf = Path(self.var_pwf.get().strip())
        arquivo_variacoes = Path(self.var_variacoes.get().strip())
        arquivo_anarede = Path(self.var_anarede.get().strip())
        pasta_saida = Path(self.var_saida.get().strip())
        arquivo_curva_dg = Path(self.var_curva_dg.get().strip()) if self.var_curva_dg.get().strip() else None
        usar_dg = self.var_usar_dg.get()

        if not arquivo_pwf.exists():
            raise FileNotFoundError("Selecione um arquivo .pwf válido.")
        if arquivo_pwf.suffix.lower() != ".pwf":
            raise ValueError("O arquivo do caso deve ter extensão .pwf")
        if not arquivo_variacoes.exists():
            raise FileNotFoundError("Selecione uma planilha de variações válida.")
        if arquivo_variacoes.suffix.lower() not in {".xls", ".xlsx"}:
            raise ValueError("A planilha de variações deve ser .xls ou .xlsx")
        if not arquivo_anarede.exists():
            raise FileNotFoundError("Selecione um executável ANAREDE.exe válido.")
        if arquivo_anarede.suffix.lower() != ".exe":
            raise ValueError("O executável do ANAREDE deve ser .exe")
        if not pasta_saida.exists():
            pasta_saida.mkdir(parents=True, exist_ok=True)
        if usar_dg:
            if not arquivo_curva_dg or not arquivo_curva_dg.exists():
                raise FileNotFoundError("Selecione um arquivo válido para a curva de geração distribuída.")
            if arquivo_curva_dg.suffix.lower() not in {".xls", ".xlsx"}:
                raise ValueError("A curva DG deve ser .xls ou .xlsx")

        exlf = self.var_exlf.get().strip()
        rela = self.var_rela.get().strip()
        modo_exibido = self.var_modo.get().strip()
        modo_variacao = self.mapa_modo_variacao.get(modo_exibido, "")
        if not hasattr(EXLF, exlf):
            raise ValueError(f"Opção EXLF inválida: {exlf}")
        if not hasattr(RELA, rela):
            raise ValueError(f"Opção RELA inválida: {rela}")
        if modo_variacao not in {"carga", "geracao", "ambos"}:
            raise ValueError("Modo inválido. Use: Carga, Geração ou Ambos.")

        return {
            "arquivo_pwf": arquivo_pwf,
            "arquivo_variacoes": arquivo_variacoes,
            "arquivo_anarede": arquivo_anarede,
            "pasta_saida": pasta_saida,
            "exlf_set": getattr(EXLF, exlf),
            "rela_set": getattr(RELA, rela),
            "modo_variacao": modo_variacao,
            "usar_dg": usar_dg,
            "arquivo_curva_dg": arquivo_curva_dg,
        }

    def executar(self):
        """Valida as entradas e inicia o worker em uma thread daemon.
        
        A separação evita que as operações de arquivo e a execução do ANAREDE
        bloqueiem o loop de eventos da interface."""
        if self.executando:
            return
        try:
            config = self.validar_entradas()
        except Exception as e:
            messagebox.showerror("Erro de validação", str(e))
            return
        self.txt_log.delete("1.0", "end")
        self.progress["value"] = 0
        self.set_estado_execucao(True)
        threading.Thread(target=self._executar_worker, args=(config,), daemon=True).start()

    def _executar_worker(self, config):
        """Executa o fluxo completo de automação em segundo plano.
        
        Etapas:
            1. prepara os diretórios temporários;
            2. lê as curvas e o caso-base;
            3. gera os cenários e o script mestre;
            4. executa o ANAREDE;
            5. classifica e lê os relatórios;
            6. salva resultados e resumo;
            7. agenda a abertura da janela de análise.
        
        Qualquer exceção é convertida em mensagem no log e em caixa de erro."""
        try:
            arquivo_pwf = config["arquivo_pwf"]
            arquivo_variacoes = config["arquivo_variacoes"]
            arquivo_anarede = config["arquivo_anarede"]
            pasta_saida = config["pasta_saida"]
            exlf_set = config["exlf_set"]
            rela_set = config["rela_set"]
            modo_variacao = config["modo_variacao"]
            usar_dg = config["usar_dg"]
            arquivo_curva_dg = config["arquivo_curva_dg"]

            nome_caso = arquivo_pwf.name
            nome_simu = arquivo_pwf.stem
            # Extrai a configuração validada para variáveis locais.
            dir_base = pasta_saida
            dir_tmp = dir_base / ".tmp"
            dir_casos = dir_base / "casos"

            self.log("====================================================")
            self.log("INÍCIO DA EXECUÇÃO")
            self.log("====================================================")
            self.set_progresso(5, "Validando", "Preparando arquivos...")

            if dir_tmp.is_dir():
                shutil.rmtree(dir_tmp)
            dir_tmp.mkdir(parents=True, exist_ok=True)
            # Define os nomes do estudo e a estrutura de diretórios da execução.
            dir_casos.mkdir(parents=True, exist_ok=True)
            arquivo_base = dir_casos / nome_caso
            shutil.copy2(arquivo_pwf, arquivo_base)

            self.log(f"Caso PWF: {arquivo_base}")
            self.log(f"Variações: {arquivo_variacoes}")
            self.log(f"ANAREDE: {arquivo_anarede}")
            self.log(f"Saída: {dir_base}")
            self.log(f"Modo: {self.var_modo.get()}")
            self.log(f"DINJ ativo: {'SIM' if usar_dg else 'NÃO'}")
            if usar_dg and arquivo_curva_dg:
                self.log(f"Curva DG: {arquivo_curva_dg}")

            # Limpa resultados temporários anteriores e preserva uma cópia do caso-base.
            self.set_progresso(15, "Curvas", "Lendo planilhas...")
            variacoes = ler_variacoes_coluna_a(arquivo_variacoes)
            self.log(f"Curva principal: {len(variacoes)} pontos")
            variacoes_dg = None
            if usar_dg and arquivo_curva_dg:
                variacoes_dg = ler_variacoes_coluna_a(arquivo_curva_dg)
                self.log(f"Curva DG: {len(variacoes_dg)} pontos")

            self.set_progresso(25, "Base", "Lendo arquivo base...")
            linhas_caso_base = ler_arquivo_base(arquivo_base)
            self.log("Arquivo base lido.")

            self.set_progresso(38, "Casos", "Gerando cenários...")
            nome_caso_base = f"{nome_simu}_0"
            casos = cria_casos(
                nome_caso_base=nome_caso_base,
                nome_simu=nome_simu,
                linhas_caso_base=linhas_caso_base,
                dir_tmp=dir_tmp,
            # Lê uma curva por linha; a curva DG só é carregada quando ativada.
                exlf_set=exlf_set,
                rela_set=rela_set,
                variacoes=variacoes,
                modo_variacao=modo_variacao,
                usar_dg=usar_dg,
                variacoes_dg=variacoes_dg,
            )
            self.log(f"Casos gerados: {len(casos)}")

            # Carrega o PWF original, que servirá de referência para todos os cenários.
            self.set_progresso(50, "Script", "Criando script mestre...")
            script_mestre = criar_script_mestre(casos=casos, dir_tmp=dir_tmp)
            self.log(f"Script: {script_mestre}")

            self.set_progresso(62, "ANAREDE", "Executando casos...")
            # Gera o cenário-base e os cenários derivados sem acumular fatores.
            executar_anarede(script_mestre, arquivo_anarede)
            self.log("Execução ANAREDE concluída.")

            self.set_progresso(76, "Relatórios", "Lendo relatórios...")
            rbar_casos = []
            rlin_casos = []
            resumo_execucao = []
            total_casos = max(1, len(casos[1:]))
            for idx, caso in enumerate(casos[1:], start=1):
                self.set_progresso(76 + int((idx / total_casos) * 12), "Relatórios", f"Caso {caso}")
                self.log(f"Processando: {caso}")
                rbar, rlin, status = ler_relatorios(caso=caso, dir_tmp=dir_tmp)
                if not status["ok"]:
                    self.log(f"PULADO {caso}: {status['status']} | {status['msg']}")
                    resumo_execucao.append({
                        "caso": caso,
                        "status": status["status"],
            # Monta o arquivo que instrui o ANAREDE a processar os casos em sequência.
                        "msg": status["msg"],
                        "evidencia": status.get("evidencia", ""),
                        "incluido_no_excel": "NAO",
                    })
                    continue
            # Inicia o ANAREDE. O retorno desta função deve ser verificado em uma evolução futura.
                rbar_casos.append({"caso": caso, "dados": rbar})
                rlin_casos.append({"caso": caso, "dados": rlin})
                resumo_execucao.append({
                    "caso": caso,
                    "status": "OK",
            # Separa os dados válidos e registra o estado de cada relatório processado.
                    "msg": "OK",
                    "evidencia": "",
                    "incluido_no_excel": "SIM",
                })

            # O caso zero é a referência; a consolidação percorre somente os casos derivados.
            if not rbar_casos and not rlin_casos:
                self.log("Nenhum caso válido para salvar.")
                self.master.after(0, lambda: messagebox.showwarning("Execução concluída", "Nenhum caso válido foi encontrado para salvar no Excel."))
                return

            self.set_progresso(92, "Excel", "Salvando planilhas...")
            arquivo_resultados = dir_tmp / "resultados.xlsx"
            salvar_resultados_em_excel(arquivo_resultados, rbar_casos, rlin_casos)
            self.log(f"Excel salvo: {arquivo_resultados}")
            arquivo_resumo = dir_tmp / "resumo_execucao.xlsx"
            try:
                pd.DataFrame(resumo_execucao).to_excel(arquivo_resumo, index=False, engine="openpyxl")
                self.log(f"Resumo salvo: {arquivo_resumo}")
            except Exception as e:
                self.log(f"Falha ao salvar resumo: {e}")
                arquivo_resumo = None

            self.ultimo_resultado = str(arquivo_resultados)
            self.ultimo_resumo = str(arquivo_resumo) if arquivo_resumo else None

            self.set_progresso(100, "Concluído", "Resultados disponíveis.")
            self.log("EXECUÇÃO FINALIZADA COM SUCESSO")

            def concluir():
                """Finaliza visualmente a execução na thread principal do Tkinter."""
                self.btn_abrir_analise.config(state="normal")
                messagebox.showinfo("Concluído", f"Resultados: {arquivo_resultados}\nResumo: {arquivo_resumo if arquivo_resumo else 'não gerado'}")
            # Interrompe a exportação quando nenhum relatório confiável foi obtido.
                self.abrir_analise()

            self.master.after(0, concluir)

        except Exception as e:
            # Cria a planilha elétrica e um resumo separado da rastreabilidade da execução.
            msg_erro = f"{type(e).__name__}: {e}"
            self.log(msg_erro)
            self.set_progresso(0, "Erro", "Execução interrompida.")
            self.lbl_status.config(bg="#f7d9d6")
            self.master.after(0, lambda msg=msg_erro: messagebox.showerror("Erro", msg))
        finally:
            self.master.after(0, lambda: self.set_estado_execucao(False))


# ============================================================
# PONTO DE ENTRADA DA APLICAÇÃO
# ============================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = AppExecucaoAnarede(root)
    root.mainloop()
