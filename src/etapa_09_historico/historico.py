"""ETAPA 9 — HISTÓRICO COMPLETO → CONSULTAS FUTURAS E AUDITORIA

Tudo o que acontece fica registado na tabela `historico`:
arquivo recebido, duplicado, processado, erro, exportação, IA...
"""
import json
from datetime import datetime

import pandas as pd

from src.comum.banco import conexao


def registrar(tipo_evento: str, nome_arquivo: str | None = None,
              importacao_id: int | None = None, detalhe=None) -> int:
    """Regista um acontecimento e devolve o número (id) dele no histórico."""
    if detalhe is not None and not isinstance(detalhe, str):
        detalhe = json.dumps(detalhe, ensure_ascii=False, default=str)
    with conexao() as con:
        cur = con.execute(
            "INSERT INTO historico (data_hora, tipo_evento, importacao_id, nome_arquivo, detalhe) "
            "VALUES (?, ?, ?, ?, ?)",
            (datetime.now().isoformat(timespec="seconds"), tipo_evento,
             importacao_id, nome_arquivo, detalhe),
        )
        return cur.lastrowid


def listar(limite: int = 30, tipo_evento: str | None = None) -> pd.DataFrame:
    sql = "SELECT id, data_hora, tipo_evento, importacao_id, nome_arquivo, detalhe FROM historico"
    params: list = []
    if tipo_evento:
        sql += " WHERE tipo_evento = ?"
        params.append(tipo_evento)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limite)
    with conexao(somente_leitura=True) as con:
        return pd.read_sql(sql, con, params=params)


def auditoria_arquivo(nome_ou_hash: str) -> pd.DataFrame:
    """Tudo o que aconteceu com um arquivo (pelo nome ou pelo hash)."""
    with conexao(somente_leitura=True) as con:
        return pd.read_sql(
            "SELECT h.data_hora, h.tipo_evento, h.importacao_id, h.nome_arquivo, h.detalhe "
            "FROM historico h LEFT JOIN controle_importacao c ON c.id = h.importacao_id "
            "WHERE h.nome_arquivo = ? OR c.hash_arquivo = ? ORDER BY h.id",
            con, params=(nome_ou_hash, nome_ou_hash),
        )


def resumo_execucao(resultados: list[dict]) -> pd.DataFrame:
    colunas = ["arquivo", "status", "linhas_lidas", "linhas_gravadas", "linhas_repetidas", "mensagem"]
    df = pd.DataFrame(resultados)
    return df[[c for c in colunas if c in df.columns]]
