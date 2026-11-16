"""ETAPA 7 — ARMAZENAMENTO EM SQL

Cada categoria tem a sua tabela: dados_construcao, dados_vendas, dados_estoque...
Cada linha guarda de onde veio (importacao_id, arquivo_origem) para auditoria.
"""
from datetime import datetime

import pandas as pd

from src.comum import logger
from src.comum.banco import PREFIXO_TABELA_DADOS, conexao, inserir_dataframe


def nome_tabela(categoria: str) -> str:
    return f"{PREFIXO_TABELA_DADOS}{categoria}"


def salvar(dados_por_categoria: dict[str, pd.DataFrame], importacao_id: int,
           nome_arquivo: str) -> int:
    total = 0
    agora = datetime.now().isoformat(timespec="seconds")
    with conexao() as con:
        for categoria, df in dados_por_categoria.items():
            df = df.copy()
            df["importacao_id"] = importacao_id
            df["arquivo_origem"] = nome_arquivo
            df["data_importacao"] = agora
            n = inserir_dataframe(con, nome_tabela(categoria), df)
            logger.info(f"{n} linha(s) gravada(s) na tabela '{nome_tabela(categoria)}'")
            total += n
    return total
