"""ETAPA 6 — CLASSIFICAÇÃO POR ÁREA

As áreas NÃO são fixas: são criadas a partir dos ficheiros que chegam
(ver src/comum/areas.py). Um ficheiro "teclados_e_ratos.xlsx" cria a área
"Teclados e ratos"; um ficheiro de vendas vai para "Vendas".

Dois modos (config CLASSIFICAR_POR):

 "ficheiro" (recomendado) → o ficheiro fica inteiro numa área, decidida por esta ordem:
    1. coluna "categoria" do próprio ficheiro, se existir (linha a linha — é o que o ficheiro diz;
       valores novos criam áreas novas);
    2. o NOME do ficheiro, se coincidir com palavras-chave de uma área conhecida (config CATEGORIAS);
    3. o NOME do ficheiro → cria (ou reutiliza) uma área com esse nome;
    4. o assunto mais frequente nas linhas (palavras-chave das áreas conhecidas);
    5. a IA, se estiver ligada, sugere um nome a partir das colunas e de uma amostra;
    6. senão → "outros".

 "linha" → cada linha vai para a área do seu conteúdo (palavras-chave), senão a do ficheiro.
"""
import pandas as pd

from config import configuracoes as cfg
from src.comum import areas, logger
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


def _categoria_do_ficheiro(df: pd.DataFrame, nome_arquivo: str, palavras) -> tuple[str, str, str]:
    """Decide UMA área para o ficheiro inteiro. Devolve (chave, nome, motivo)."""
    conhecida = categoria_do_texto(nome_arquivo.replace("_", " "), palavras)
    if conhecida:
        return conhecida, areas.nome_area(conhecida), "nome do ficheiro"
    pelo_nome = areas.area_do_nome(nome_arquivo)
    if pelo_nome:
        return (*pelo_nome, "nome do ficheiro")
    amostra = df.head(AMOSTRA_VOTACAO).astype(str).agg(" ".join, axis=1)
    votos = amostra.map(lambda t: categoria_do_texto(t, palavras)).dropna()
    if not votos.empty:
        chave = votos.mode().iat[0]
        return chave, areas.nome_area(chave), f"assunto mais frequente ({votos.value_counts().iat[0]} de {len(amostra)} linhas)"
    if cfg.IA.get("nomear_areas", True):
        from src.etapa_10_ia.classificacao_ia import sugerir_nome_area   # só se precisar
        sugestao = sugerir_nome_area(df)
        if sugestao:
            return (*areas.area_de_texto(sugestao), "sugestão da IA")
    return cfg.CATEGORIA_PADRAO, "Outros", "nenhuma pista encontrada"


def classificar(df: pd.DataFrame, nome_arquivo: str) -> dict[str, pd.DataFrame]:
    palavras = _palavras_por_categoria()
    mapa = _mapa_nomes()
    df = df.copy()

    if getattr(cfg, "CLASSIFICAR_POR", "ficheiro") == "ficheiro":
        if cfg.COLUNA_CATEGORIA in df.columns and df[cfg.COLUNA_CATEGORIA].notna().any():
            # o ficheiro já diz a área de cada linha → respeita (valores novos criam áreas novas)
            valores = df[cfg.COLUNA_CATEGORIA].dropna().astype(str).str.strip().unique()
            escolhas = {}
            for v in valores:
                chave = mapa.get(normalizar(v))
                escolhas[v] = (chave, areas.nome_area(chave)) if chave else areas.area_de_texto(v)
            for chave, nome in filter(None, escolhas.values()):
                areas.registar(chave, nome, f"coluna '{cfg.COLUNA_CATEGORIA}' de {nome_arquivo}")
            cat, nome, _ = _categoria_do_ficheiro(df, nome_arquivo, palavras)
            areas.registar(cat, nome, nome_arquivo)
            df[cfg.COLUNA_CATEGORIA] = df[cfg.COLUNA_CATEGORIA].astype("string").str.strip().map(
                lambda v: (escolhas.get(v) or (cat,))[0] if pd.notna(v) else cat)
            logger.info(f"Área decidida por: coluna '{cfg.COLUNA_CATEGORIA}' do ficheiro")
        else:
            cat, nome, motivo = _categoria_do_ficheiro(df, nome_arquivo, palavras)
            areas.registar(cat, nome, f"{motivo}: {nome_arquivo}")
            df[cfg.COLUNA_CATEGORIA] = cat
            logger.info(f"Área: {nome} (decidida por {motivo})")

    else:
        _classificar_linhas(df, nome_arquivo, palavras, mapa)

    grupos = {cat: grupo.reset_index(drop=True) for cat, grupo in df.groupby(cfg.COLUNA_CATEGORIA)}
    for cat, grupo in grupos.items():
        logger.info(f"{areas.nome_area(cat):<12} → {len(grupo)} linha(s)")
    return grupos


def _classificar_linhas(df: pd.DataFrame, nome_arquivo: str, palavras, mapa) -> None:
    """Modo "linha": cada linha pela sua coluna categoria, pelo seu texto, ou pelo nome do ficheiro."""
    categoria_arquivo = categoria_do_texto(nome_arquivo.replace("_", " "), palavras)
    if not categoria_arquivo and (pelo_nome := areas.area_do_nome(nome_arquivo)):
        categoria_arquivo = pelo_nome[0]
        areas.registar(*pelo_nome, f"nome do ficheiro: {nome_arquivo}")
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
