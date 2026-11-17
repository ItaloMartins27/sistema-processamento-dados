"""ETAPA 7 — ARMAZENAMENTO EM SQL

Cada categoria tem a sua tabela: dados_construcao, dados_vendas, dados_estoque...
Cada linha guarda de onde veio (importacao_id, arquivo_origem) para auditoria.

Linhas repetidas entre ficheiros: cada linha recebe uma "impressão digital"
(coluna hash_linha) calculada só com os dados do negócio. Se a mesma linha já
estiver guardada (vinda de outro ficheiro), não é gravada outra vez
(config DUPLICADOS_ENTRE_FICHEIROS).
"""
from datetime import datetime

import pandas as pd

from config import configuracoes as cfg
from src.comum import logger
from src.comum.banco import PREFIXO_TABELA_DADOS, colunas_da_tabela, conexao, inserir_dataframe, tabela_existe

COLUNA_HASH = "hash_linha"
# colunas que NÃO contam para dizer se duas linhas são iguais (dependem do ficheiro, não do negócio)
FORA_DO_HASH = {"outlier", "outlier_colunas", "folha_origem", COLUNA_HASH, cfg.COLUNA_CATEGORIA}


def hash_linhas(df: pd.DataFrame) -> pd.Series:
    """Impressão digital de cada linha (rápida mesmo com milhões de linhas)."""
    colunas = sorted(c for c in df.columns if c not in FORA_DO_HASH)
    if not colunas:
        return pd.Series([""] * len(df), index=df.index)
    valores = df[colunas].astype(str)
    valores.columns = colunas
    return pd.util.hash_pandas_object(valores, index=False).map(lambda h: f"{h:016x}")


def _hashes_existentes(con, tabela: str) -> set[str]:
    if not tabela_existe(con, tabela) or COLUNA_HASH not in colunas_da_tabela(con, tabela):
        return set()
    return {h for (h,) in con.execute(f'SELECT "{COLUNA_HASH}" FROM "{tabela}" WHERE "{COLUNA_HASH}" IS NOT NULL')}


def nome_tabela(categoria: str) -> str:
    return f"{PREFIXO_TABELA_DADOS}{categoria}"


def salvar(dados_por_categoria: dict[str, pd.DataFrame], importacao_id: int,
           nome_arquivo: str) -> tuple[int, int]:
    """Grava cada área na sua tabela. Devolve (linhas gravadas, linhas que já existiam)."""
    total, repetidas = 0, 0
    agora = datetime.now().isoformat(timespec="seconds")
    ignorar = getattr(cfg, "DUPLICADOS_ENTRE_FICHEIROS", "ignorar") == "ignorar"
    with conexao() as con:
        for categoria, df in dados_por_categoria.items():
            tabela = nome_tabela(categoria)
            df = df.copy()
            df[COLUNA_HASH] = hash_linhas(df)
            if ignorar:
                ja_existem = df[COLUNA_HASH].isin(_hashes_existentes(con, tabela))
                if ja_existem.any():
                    logger.aviso(f"{int(ja_existem.sum())} linha(s) já estavam em '{tabela}' "
                                 f"(vindas de outro ficheiro) → não gravadas outra vez")
                    repetidas += int(ja_existem.sum())
                    df = df[~ja_existem]
            if df.empty:
                continue
            df["importacao_id"] = importacao_id
            df["arquivo_origem"] = nome_arquivo
            df["data_importacao"] = agora
            n = inserir_dataframe(con, tabela, df)
            logger.info(f"{n} linha(s) gravada(s) na tabela '{tabela}'")
            total += n
    return total, repetidas
