"""ETAPA 4 — POWER QUERY / PYTHON (leitura dos dados)

Lê o arquivo para um DataFrame do pandas.

Power Query: se a equipa preferir preparar os dados no Excel/Power BI,
basta o Power Query exportar o resultado (CSV ou XLSX) para dados/entrada/ —
o sistema trata-o como qualquer outro arquivo.

Para suportar um formato novo: crie uma função ler_xxx(caminho) e registe-a
no dicionário LEITORES (e acrescente a extensão em config EXTENSOES_ACEITAS).
"""
from pathlib import Path

import pandas as pd

from config import configuracoes as cfg
from src.comum import logger


def ler_csv(caminho: Path) -> pd.DataFrame:
    ultimo_erro = None
    for encoding in cfg.ENCODINGS_TENTATIVA:
        try:
            # sep=None + engine="python" → deteta sozinho ; , tab |
            return pd.read_csv(caminho, sep=None, engine="python", encoding=encoding,
                               dtype=str, skip_blank_lines=True)
        except UnicodeDecodeError as e:
            ultimo_erro = e
    raise ValueError(f"Não foi possível ler o texto do arquivo: {ultimo_erro}")


def ler_excel(caminho: Path) -> pd.DataFrame:
    return pd.read_excel(caminho, dtype=str)


def ler_json(caminho: Path) -> pd.DataFrame:
    return pd.read_json(caminho, dtype=False).astype(str)


LEITORES = {
    ".csv": ler_csv,
    ".txt": ler_csv,
    ".xlsx": ler_excel,
    ".xls": ler_excel,
    ".json": ler_json,
}


def ler_arquivo(caminho: Path) -> pd.DataFrame:
    leitor = LEITORES.get(caminho.suffix.lower())
    if leitor is None:
        raise ValueError(f"Sem leitor para a extensão {caminho.suffix}")
    df = leitor(caminho)
    logger.info(f"Lido com '{leitor.__name__}': {len(df)} linhas × {len(df.columns)} colunas")
    logger.info(f"Colunas originais: {list(df.columns)}")
    return df
