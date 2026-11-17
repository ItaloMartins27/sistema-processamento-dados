"""ETAPA 6 — CLASSIFICAÇÃO POR CATEGORIA (Construção | Vendas | Estoque | ...)

Dois modos (config CLASSIFICAR_POR):

 "ficheiro" (recomendado para análise) → o ficheiro fica inteiro numa área, decidida por:
    1. coluna "categoria" do próprio ficheiro, se existir (linha a linha — é o que o ficheiro diz);
    2. o NOME do ficheiro (ex.: "vendas_novembro.xlsx" → Vendas);
    3. o assunto mais frequente nas linhas (palavras-chave);
    4. senão → categoria padrão ("outros").

 "linha" → cada linha vai para a área do seu conteúdo
    (coluna categoria → palavras-chave da linha → nome do ficheiro → "outros").

As categorias e palavras-chave estão em config/configuracoes.py (CATEGORIAS).
A Etapa 10 (IA) pode reclassificar depois o que ficou em "outros".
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


AMOSTRA_VOTACAO = 5000   # linhas analisadas para descobrir o assunto do ficheiro (rápido em ficheiros enormes)


def _categoria_do_ficheiro(df: pd.DataFrame, nome_arquivo: str, palavras) -> tuple[str, str]:
    """Decide UMA área para o ficheiro inteiro. Devolve (área, motivo)."""
    pelo_nome = categoria_do_texto(nome_arquivo.replace("_", " "), palavras)
    if pelo_nome:
        return pelo_nome, "nome do ficheiro"
    amostra = df.head(AMOSTRA_VOTACAO).astype(str).agg(" ".join, axis=1)
    votos = amostra.map(lambda t: categoria_do_texto(t, palavras)).dropna()
    if not votos.empty:
        return votos.mode().iat[0], f"assunto mais frequente ({votos.value_counts().iat[0]} de {len(amostra)} linhas)"
    return cfg.CATEGORIA_PADRAO, "nenhuma pista encontrada"


def classificar(df: pd.DataFrame, nome_arquivo: str) -> dict[str, pd.DataFrame]:
    palavras = _palavras_por_categoria()
    mapa = _mapa_nomes()
    df = df.copy()

    if getattr(cfg, "CLASSIFICAR_POR", "ficheiro") == "ficheiro":
        cat, motivo = _categoria_do_ficheiro(df, nome_arquivo, palavras)
        if cfg.COLUNA_CATEGORIA in df.columns:     # o ficheiro já diz a área de cada linha → respeita
            indicada = df[cfg.COLUNA_CATEGORIA].map(lambda v: mapa.get(normalizar(v)) if pd.notna(v) else None)
            if indicada.notna().any():
                df[cfg.COLUNA_CATEGORIA] = indicada.fillna(cat)
                motivo = f"coluna '{cfg.COLUNA_CATEGORIA}' do ficheiro"
            else:
                df[cfg.COLUNA_CATEGORIA] = cat
        else:
            df[cfg.COLUNA_CATEGORIA] = cat
        logger.info(f"Área decidida por: {motivo}")

    else:
        _classificar_linhas(df, nome_arquivo, palavras, mapa)

    grupos = {cat: grupo.reset_index(drop=True) for cat, grupo in df.groupby(cfg.COLUNA_CATEGORIA)}
    for cat, grupo in grupos.items():
        nome = cfg.CATEGORIAS.get(cat, {}).get("nome", cat.capitalize())
        logger.info(f"{nome:<12} → {len(grupo)} linha(s)")
    return grupos


def _classificar_linhas(df: pd.DataFrame, nome_arquivo: str, palavras, mapa) -> None:
    """Modo "linha": cada linha pela sua coluna categoria, pelo seu texto, ou pelo nome do ficheiro."""
    categoria_arquivo = categoria_do_texto(nome_arquivo.replace("_", " "), palavras)
    texto_linhas = df.astype(str).agg(" ".join, axis=1)
    coluna_existente = df[cfg.COLUNA_CATEGORIA] if cfg.COLUNA_CATEGORIA in df.columns else None
    categorias = []
    for i, texto in texto_linhas.items():
        cat = None
        if coluna_existente is not None and pd.notna(coluna_existente.at[i]):
            cat = mapa.get(normalizar(coluna_existente.at[i]))
        cat = cat or categoria_do_texto(texto, palavras) or categoria_arquivo or cfg.CATEGORIA_PADRAO
        categorias.append(cat)
    df[cfg.COLUNA_CATEGORIA] = categorias
