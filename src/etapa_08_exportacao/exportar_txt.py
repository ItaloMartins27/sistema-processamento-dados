"""ETAPA 8 — DADOS TRATADOS → EXPORTAÇÃO TXT → USO PELOS ANALISTAS

Gera uma pasta por execução em saida/txt/AAAA-MM-DD_HHMMSS/ com um TXT por
categoria (separado por tabulação — abre direto no Excel).
"""
from datetime import datetime
from pathlib import Path

import pandas as pd

from config import configuracoes as cfg
from src.comum import logger


def exportar(dados_por_categoria: dict[str, pd.DataFrame]) -> list[Path]:
    pasta = cfg.PASTAS["saida_txt"] / datetime.now().strftime("%Y-%m-%d_%H%M%S")
    pasta.mkdir(parents=True, exist_ok=True)
    gerados = []
    for categoria, df in sorted(dados_por_categoria.items()):
        caminho = pasta / f"{categoria}.txt"
        df.to_csv(caminho, sep=cfg.TXT_SEPARADOR, index=False, encoding="utf-8-sig")
        gerados.append(caminho)
        logger.info(f"{caminho.relative_to(cfg.RAIZ)}  ({len(df)} linhas)")
    return gerados
