"""ETAPA 6 — CLASSIFICAÇÃO POR CATEGORIA (Construção | Vendas | Estoque | ...)

Regra para cada linha, por ordem:
 1. Se o arquivo já tiver a coluna "categoria" com um valor conhecido → usa-o.
 (opção) Se PRIORIZAR_NOME_DO_ARQUIVO = True e o nome indicar a categoria → usa-a.
 2. Conta as palavras-chave de cada categoria no texto da linha → a que tiver mais ganha.
 3. Se nada for encontrado na linha, tenta pelo NOME do arquivo.
 4. Senão → categoria padrão ("outros"). A Etapa 10 (IA) pode reclassificar depois.

As categorias e palavras-chave estão em config/configuracoes.py (CATEGORIAS).
"""
import pandas as pd

from config import configuracoes as cfg
from src.comum import logger
from src.comum.texto import normalizar


def _palavras_por_categoria() -> dict[str, list[str]]:
    return {chave: [normalizar(p) for p in dados["palavras_chave"]]
            for chave, dados in cfg.CATEGORIAS.items()}


def _mapa_nomes() -> dict[str, str]:
    """Aceita tanto 'construcao' como 'Construção' na coluna categoria."""
    mapa = {}
    for chave, dados in cfg.CATEGORIAS.items():
        mapa[normalizar(chave)] = chave
        mapa[normalizar(dados["nome"])] = chave
    return mapa


def categoria_do_texto(texto: str, palavras: dict[str, list[str]]) -> str | None:
    texto = normalizar(texto)
    pontos = {cat: sum(texto.count(p) for p in lista) for cat, lista in palavras.items()}
    melhor = max(pontos, key=pontos.get, default=None)
    return melhor if melhor and pontos[melhor] > 0 else None


def classificar(df: pd.DataFrame, nome_arquivo: str) -> dict[str, pd.DataFrame]:
    palavras = _palavras_por_categoria()
    mapa = _mapa_nomes()
    categoria_arquivo = categoria_do_texto(nome_arquivo.replace("_", " "), palavras)

    texto_linhas = df.astype(str).agg(" ".join, axis=1)
    coluna_existente = df[cfg.COLUNA_CATEGORIA] if cfg.COLUNA_CATEGORIA in df.columns else None

    categorias = []
    for i, texto in texto_linhas.items():
        cat = None
        if coluna_existente is not None and pd.notna(coluna_existente.at[i]):
            cat = mapa.get(normalizar(coluna_existente.at[i]))
        if not cat and cfg.PRIORIZAR_NOME_DO_ARQUIVO:
            cat = categoria_arquivo
        cat = cat or categoria_do_texto(texto, palavras) or categoria_arquivo or cfg.CATEGORIA_PADRAO
        categorias.append(cat)

    df = df.copy()
    df[cfg.COLUNA_CATEGORIA] = categorias

    grupos = {cat: grupo.reset_index(drop=True) for cat, grupo in df.groupby(cfg.COLUNA_CATEGORIA)}
    for cat, grupo in grupos.items():
        nome = cfg.CATEGORIAS.get(cat, {}).get("nome", cat.capitalize())
        logger.info(f"{nome:<12} → {len(grupo)} linha(s)")
    return grupos
