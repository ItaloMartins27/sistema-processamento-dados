"""ETAPA 10b — CONSULTAS EM TEXTO NATURAL DOS DADOS

O utilizador escreve a pergunta em português; a IA transforma-a em SQL;
o sistema executa a consulta em MODO SÓ-LEITURA (nada pode ser alterado).

Exemplo:  python main.py perguntar "qual o total vendido por cliente?"
"""
import re

import pandas as pd

from src.comum import logger
from src.comum.banco import conexao, descrever_esquema
from src.etapa_10_ia import cliente_ia

PROIBIDO = re.compile(r"\b(insert|update|delete|drop|alter|create|replace|attach|pragma)\b", re.I)


def executar_sql(sql: str) -> pd.DataFrame:
    sql = sql.strip().rstrip(";").strip()
    if not re.match(r"^(select|with)\b", sql, re.I) or ";" in sql or PROIBIDO.search(sql):
        raise ValueError("Só são permitidas consultas de leitura (SELECT).")
    with conexao(somente_leitura=True) as con:
        return pd.read_sql(sql, con)


def gerar_sql(pergunta: str) -> str | None:
    resposta = cliente_ia.perguntar(
        sistema=(
            "Convertes perguntas em português para UMA consulta SQLite de leitura (SELECT). "
            "Responde APENAS com o SQL, sem explicações nem ```."
        ),
        prompt=f"Esquema do banco:\n{descrever_esquema()}\n\nPergunta: {pergunta}",
    )
    if not resposta:
        return None
    return re.sub(r"```(?:sql)?", "", resposta).strip()


def perguntar_aos_dados(pergunta: str) -> tuple[str | None, pd.DataFrame | None]:
    disponivel, motivo = cliente_ia.ia_disponivel()
    if not disponivel:
        logger.aviso(f"Consultas em texto natural precisam da IA ({motivo}).")
        logger.info("Alternativa local: python main.py sql \"SELECT ... \"")
        logger.info(f"Tabelas disponíveis:\n{descrever_esquema()}")
        return None, None
    sql = gerar_sql(pergunta)
    if not sql:
        return None, None
    logger.info(f"SQL gerado pela IA:\n{sql}")
    return sql, executar_sql(sql)
