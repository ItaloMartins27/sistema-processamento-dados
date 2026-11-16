"""ETAPA 5 — TRATAMENTO E LIMPEZA DOS DADOS

Cada passo de limpeza é uma função independente registada na lista
PASSOS_LIMPEZA. Para:
  - DESLIGAR um passo  → ponha False em config LIMPEZA
  - RETIRAR um passo   → apague a linha da lista PASSOS_LIMPEZA
  - CRIAR um passo     → escreva def meu_passo(df) -> (df, "mensagem")
                         e acrescente-o à lista
"""
import pandas as pd

from config import configuracoes as cfg
from src.comum import logger
from src.comum.texto import nome_coluna

VALORES_VAZIOS = ["", "nan", "NaN", "None", "null", "NULL", "-", "n/a", "N/A"]

def padronizar_colunas(df):
    antigas = list(df.columns)
    novas, vistos = [], {}
    for c in antigas:
        n = nome_coluna(c)
        if n in vistos:             # evita colunas com nome repetido
            vistos[n] += 1
            n = f"{n}_{vistos[n]}"
        else:
            vistos[n] = 0
        novas.append(n)
    df.columns = novas
    alteradas = sum(a != n for a, n in zip(antigas, novas))
    return df, f"{alteradas} nome(s) de coluna padronizados → {novas}"

def remover_espacos(df):
    for c in df.select_dtypes(include="object").columns:
        df[c] = df[c].str.strip().str.replace(r"\s+", " ", regex=True)
    df = df.replace(VALORES_VAZIOS, pd.NA)
    return df, "espaços extra removidos e valores vazios uniformizados"

def remover_linhas_vazias(df):
    antes = len(df)
    df = df.dropna(how="all")
    return df, f"{antes - len(df)} linha(s) totalmente vazia(s) removida(s)"

def remover_duplicados(df):
    antes = len(df)
    df = df.drop_duplicates()
    return df, f"{antes - len(df)} linha(s) duplicada(s) removida(s)"

def _eh_coluna_data(coluna: str) -> bool:
    return any(p in coluna for p in cfg.PALAVRAS_COLUNA_DATA)

def converter_datas(df):
    convertidas = []
    for c in df.columns:
        if _eh_coluna_data(c) and df[c].dtype == object:
            datas = pd.to_datetime(df[c], dayfirst=True, errors="coerce", format="mixed")
            if datas.notna().sum() > 0:
                df[c] = datas.dt.strftime("%Y-%m-%d")
                convertidas.append(c)
    return df, f"colunas de data convertidas para AAAA-MM-DD: {convertidas or 'nenhuma'}"

def converter_numeros(df):
    convertidas = []
    for c in df.select_dtypes(include="object").columns:
        if c == cfg.COLUNA_CATEGORIA or _eh_coluna_data(c):
            continue
        original = df[c].dropna()
        if original.empty:
            continue
        s = df[c].astype("string").str.replace(r"[€$%\s]", "", regex=True)
        com_virgula = s.str.contains(",", na=False)
        # formato europeu: 1.234,50 → 1234.50
        s = s.mask(com_virgula, s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
        numeros = pd.to_numeric(s, errors="coerce")
        if numeros.notna().sum() >= 0.8 * len(original):   # 80% dos valores são números
            df[c] = numeros
            convertidas.append(c)
    return df, f"colunas convertidas para número: {convertidas or 'nenhuma'}"

def marcar_outliers(df):
    numericas = [c for c in df.select_dtypes(include="number").columns
                 if not c.startswith(("id", "codigo", "cod_"))]
    df["outlier"] = 0
    df["outlier_colunas"] = ""
    total = 0
    for c in numericas:
        serie = df[c].dropna()
        if len(serie) < 4:
            continue
        q1, q3 = serie.quantile(0.25), serie.quantile(0.75)
        iqr = q3 - q1
        lim_inf, lim_sup = q1 - cfg.OUTLIER_FATOR_IQR * iqr, q3 + cfg.OUTLIER_FATOR_IQR * iqr
        mascara = (df[c] < lim_inf) | (df[c] > lim_sup)
        if mascara.any():
            df.loc[mascara, "outlier"] = 1
            df.loc[mascara, "outlier_colunas"] = (df.loc[mascara, "outlier_colunas"] + f"{c};")
            total += int(mascara.sum())
    return df, f"{int(df['outlier'].sum())} linha(s) marcada(s) como outlier (IQR × {cfg.OUTLIER_FATOR_IQR}) — não foram apagadas"

def preencher_texto_vazio(df):
    valor = cfg.LIMPEZA.get("preencher_texto_vazio")
    if valor is None:
        return df, "valores vazios mantidos como NULL"
    colunas = df.select_dtypes(include=["object", "string"]).columns
    df[colunas] = df[colunas].fillna(valor)
    return df, f"textos vazios preenchidos com {valor!r}"

# (chave em config LIMPEZA, função) — a ORDEM importa
PASSOS_LIMPEZA = [
    ("padronizar_colunas", padronizar_colunas),
    ("remover_espacos", remover_espacos),
    ("remover_linhas_vazias", remover_linhas_vazias),
    ("remover_duplicados", remover_duplicados),
    ("converter_datas", converter_datas),
    ("converter_numeros", converter_numeros),
    ("marcar_outliers", marcar_outliers),
    ("preencher_texto_vazio", preencher_texto_vazio),
]

def limpar(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = df.copy()
    relatorio = {"linhas_antes": len(df)}
    for chave, funcao in PASSOS_LIMPEZA:
        ativo = cfg.LIMPEZA.get(chave, True)
        if ativo is False:
            logger.info(f"[{chave}] desligado na configuração")
            continue
        df, mensagem = funcao(df)
        relatorio[chave] = mensagem
        logger.info(f"[{chave}] {mensagem}")
    df = df.reset_index(drop=True)
    relatorio["linhas_depois"] = len(df)
    logger.info(f"Resultado: {relatorio['linhas_antes']} → {len(df)} linhas")
    return df, relatorio
