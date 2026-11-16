"""ETAPA 10a — RESUMOS AUTOMÁTICOS

Sempre gera um resumo estatístico LOCAL de cada tabela de dados.
Se a IA estiver disponível, acrescenta um resumo escrito pelo Claude.
Resultado: saida/resumos/resumo_AAAA-MM-DD_HHMMSS.txt
"""
from datetime import datetime
from pathlib import Path

import pandas as pd

from config import configuracoes as cfg
from src.comum import logger
from src.comum.banco import PREFIXO_TABELA_DADOS, conexao, tabelas_de_dados
from src.etapa_10_ia import cliente_ia

COLUNAS_TECNICAS = {"importacao_id", "outlier", "arquivo_origem", "data_importacao", "outlier_colunas"}


def estatisticas_locais(tabela: str, df: pd.DataFrame) -> str:
    categoria = tabela.removeprefix(PREFIXO_TABELA_DADOS)
    nome = cfg.CATEGORIAS.get(categoria, {}).get("nome", categoria.capitalize())
    linhas = [f"### {nome} (tabela {tabela})",
              f"Registos: {len(df)} | Arquivos de origem: {df['arquivo_origem'].nunique() if 'arquivo_origem' in df else '-'}"]
    if "outlier" in df:
        linhas.append(f"Linhas marcadas como outlier: {int(pd.to_numeric(df['outlier'], errors='coerce').fillna(0).sum())}")
    for c in df.columns:
        if c in COLUNAS_TECNICAS or c.startswith("id"):
            continue
        serie = pd.to_numeric(df[c], errors="coerce")
        if serie.notna().sum() >= max(1, 0.8 * df[c].notna().sum()) and df[c].notna().any():
            linhas.append(f"  {c}: soma={serie.sum():,.2f} | média={serie.mean():,.2f} | "
                          f"mediana={serie.median():,.2f} | mín={serie.min():,.2f} | máx={serie.max():,.2f}")
        elif any(p in c for p in cfg.PALAVRAS_COLUNA_DATA):
            datas = df[c].dropna().astype(str)
            datas = datas[datas != ""]
            if not datas.empty:
                linhas.append(f"  {c}: de {datas.min()} a {datas.max()}")
        elif df[c].nunique() <= 15 and c != cfg.COLUNA_CATEGORIA:
            top = df[c].value_counts().head(3)
            linhas.append(f"  {c}: mais frequentes → " + ", ".join(f"{k} ({v})" for k, v in top.items()))
    return "\n".join(linhas)


def gerar_resumos() -> Path | None:
    with conexao(somente_leitura=True) as con:
        tabelas = {t: pd.read_sql(f'SELECT * FROM "{t}"', con) for t in tabelas_de_dados(con)}
    if not tabelas:
        logger.aviso("Ainda não há dados no banco para resumir.")
        return None

    blocos_locais = [estatisticas_locais(t, df) for t, df in tabelas.items()]
    texto_local = "\n\n".join(blocos_locais)
    for bloco in blocos_locais:
        logger.info(bloco.splitlines()[0] + " — " + bloco.splitlines()[1])

    texto_ia = None
    disponivel, motivo = cliente_ia.ia_disponivel()
    if disponivel and cfg.IA.get("resumos_automaticos"):
        n = cfg.IA["linhas_amostra_resumo"]
        amostras = "\n\n".join(
            f"Amostra de {t}:\n{df.drop(columns=[c for c in COLUNAS_TECNICAS if c in df]).head(n).to_csv(index=False)}"
            for t, df in tabelas.items()
        )
        texto_ia = cliente_ia.perguntar(
            sistema="És um analista de dados. Escreve em português de Portugal, de forma clara e objetiva.",
            prompt=(
                "Com base nas estatísticas e amostras abaixo, escreve um resumo executivo para a equipa "
                "de analistas: principais números por categoria, tendências, pontos de atenção "
                "(ex.: outliers, valores em falta) e 3 sugestões de análise. Máximo 300 palavras.\n\n"
                f"ESTATÍSTICAS:\n{texto_local}\n\nAMOSTRAS:\n{amostras}"
            ),
        )
    else:
        logger.info(f"Resumo por IA não gerado ({motivo}) — apenas resumo estatístico local.")

    cfg.PASTAS["saida_resumos"].mkdir(parents=True, exist_ok=True)
    caminho = cfg.PASTAS["saida_resumos"] / f"resumo_{datetime.now():%Y-%m-%d_%H%M%S}.txt"
    conteudo = f"RESUMO AUTOMÁTICO — {datetime.now():%d/%m/%Y %H:%M}\n\n== ESTATÍSTICAS (local) ==\n{texto_local}\n"
    if texto_ia:
        conteudo += f"\n== RESUMO ESCRITO PELA IA ({cfg.IA['modelo']}) ==\n{texto_ia}\n"
    caminho.write_text(conteudo, encoding="utf-8")
    logger.info(f"Resumo guardado em {caminho.relative_to(cfg.RAIZ)}")
    return caminho
