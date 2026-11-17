"""ETAPA 10c — CLASSIFICAÇÃO AUTOMÁTICA (por IA)

As linhas que as palavras-chave não conseguiram classificar ficam na tabela
"dados_outros". Aqui a IA lê essas linhas e move-as para a categoria certa.
"""
import json

import pandas as pd

from config import configuracoes as cfg
from src.comum import areas, logger
from src.comum.banco import conexao, inserir_dataframe, tabela_existe
from src.etapa_07_armazenamento.armazenamento import nome_tabela
from src.etapa_09_historico import historico
from src.etapa_10_ia import cliente_ia


def reclassificar_outros(importacao_ids: list[int]) -> int:
    tabela_outros = nome_tabela(cfg.CATEGORIA_PADRAO)
    if not importacao_ids:
        return 0
    with conexao(somente_leitura=True) as con:
        if not tabela_existe(con, tabela_outros):
            logger.info("Nenhuma linha por classificar (tabela 'outros' vazia).")
            return 0
        marcadores = ",".join("?" * len(importacao_ids))
        df = pd.read_sql(
            f'SELECT rowid AS _rowid, * FROM "{tabela_outros}" WHERE importacao_id IN ({marcadores}) LIMIT ?',
            con, params=[*importacao_ids, cfg.IA["max_linhas_classificacao"]],
        )
    if df.empty:
        logger.info("Nenhuma linha por classificar nesta execução.")
        return 0

    disponivel, motivo = cliente_ia.ia_disponivel()
    if not disponivel or not cfg.IA.get("classificacao_automatica"):
        logger.info(f"{len(df)} linha(s) ficaram em '{cfg.CATEGORIA_PADRAO}' — classificação por IA não executada ({motivo}).")
        return 0

    categorias = areas.listar()        # áreas da configuração + as criadas pelos ficheiros
    colunas_conteudo = [c for c in df.columns if c not in
                        ("_rowid", "importacao_id", "arquivo_origem", "data_importacao",
                         "outlier", "outlier_colunas", cfg.COLUNA_CATEGORIA)]
    linhas = [{"id": int(r["_rowid"]), **{c: str(r[c]) for c in colunas_conteudo}}
              for _, r in df.iterrows()]

    resposta = cliente_ia.perguntar(
        sistema="Classificas registos de uma empresa em categorias. Responde só com JSON.",
        prompt=(
            f"Categorias possíveis (chave: nome): {json.dumps(categorias, ensure_ascii=False)}. "
            f"Se nenhuma servir usa \"{cfg.CATEGORIA_PADRAO}\".\n"
            "Devolve um objeto JSON {\"<id>\": \"<chave_da_categoria>\"} para cada registo.\n\n"
            f"Registos:\n{json.dumps(linhas, ensure_ascii=False)}"
        ),
    )
    if resposta is None:      # IA falhou (o motivo já foi mostrado)
        return 0
    decisao = cliente_ia.extrair_json(resposta)
    if not isinstance(decisao, dict):
        logger.aviso("Resposta da IA não pôde ser lida — linhas mantidas em 'outros'.")
        return 0

    movidas = 0
    with conexao() as con:
        for categoria in set(decisao.values()):
            if categoria not in categorias:
                continue
            ids = [int(i) for i, c in decisao.items() if c == categoria and str(i).isdigit()]
            bloco = df[df["_rowid"].isin(ids)].copy()
            if bloco.empty:
                continue
            bloco[cfg.COLUNA_CATEGORIA] = categoria
            inserir_dataframe(con, nome_tabela(categoria), bloco.drop(columns="_rowid"))
            con.execute(f'DELETE FROM "{tabela_outros}" WHERE rowid IN ({",".join("?" * len(ids))})', ids)
            movidas += len(bloco)
            logger.info(f"IA moveu {len(bloco)} linha(s) de '{cfg.CATEGORIA_PADRAO}' → '{categoria}'")
    historico.registrar("classificacao_ia", detalhe={"linhas_movidas": movidas, "analisadas": len(df)})
    return movidas


def sugerir_nome_area(df: pd.DataFrame) -> str | None:
    """Quando nem o nome do ficheiro nem as palavras-chave dizem o assunto, a IA lê as
    colunas e uma pequena amostra e sugere o nome da área (ex.: "Periféricos informáticos").
    Devolve None se a IA estiver desligada ou indisponível."""
    disponivel, _ = cliente_ia.ia_disponivel()
    if not disponivel or df.empty:
        return None
    existentes = list(areas.listar().values())
    amostra = df.head(10).astype(str).to_dict(orient="records")
    resposta = cliente_ia.perguntar(
        sistema="Dás nomes curtos a conjuntos de dados de empresas, em português de Portugal. Responde só com o nome.",
        prompt=(
            "Qual é o assunto destes dados? Responde com um nome de área de negócio com 1 a 3 palavras "
            "(ex.: \"Periféricos informáticos\", \"Frota\", \"Recursos humanos\").\n"
            f"Se servir uma destas áreas que já existem, usa exatamente o mesmo nome: {existentes}\n\n"
            f"Colunas: {list(df.columns)}\nAmostra: {json.dumps(amostra, ensure_ascii=False)[:4000]}"
        ),
    )
    if not resposta:
        return None
    nome = resposta.strip().strip('"').splitlines()[0][:40]
    return nome or None
