"""ETAPA 2 — CONTROLE DE IMPORTAÇÃO (Banco de Dados)

Cada arquivo que chega recebe um registo na tabela `controle_importacao`
com o seu estado: recebido → processado | duplicado | erro.
"""
from datetime import datetime
from pathlib import Path

from src.comum import logger
from src.comum.banco import conexao


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def registrar_recebimento(arquivo: Path) -> int:
    with conexao() as con:
        cur = con.execute(
            "INSERT INTO controle_importacao (nome_arquivo, tamanho_bytes, data_recebimento, status) "
            "VALUES (?, ?, ?, 'recebido')",
            (arquivo.name, arquivo.stat().st_size, _agora()),
        )
        importacao_id = cur.lastrowid
    logger.info(f"Importação nº {importacao_id} registada para '{arquivo.name}' (status: recebido)")
    return importacao_id


def atualizar(importacao_id: int, **campos) -> None:
    """Ex.: atualizar(5, status='processado', linhas_lidas=100)"""
    if campos.get("status") in ("processado", "duplicado", "erro"):
        campos.setdefault("data_conclusao", _agora())
    sets = ", ".join(f"{k} = ?" for k in campos)
    with conexao() as con:
        con.execute(f"UPDATE controle_importacao SET {sets} WHERE id = ?",
                    (*campos.values(), importacao_id))


def buscar_por_hash(hash_arquivo: str, ignorar_id: int | None = None) -> dict | None:
    """Procura uma importação ANTERIOR, já processada, com o mesmo conteúdo."""
    with conexao(somente_leitura=True) as con:
        linha = con.execute(
            "SELECT id, nome_arquivo, data_conclusao FROM controle_importacao "
            "WHERE hash_arquivo = ? AND status = 'processado' AND id != ? "
            "ORDER BY id LIMIT 1",
            (hash_arquivo, ignorar_id or -1),
        ).fetchone()
    if linha:
        return {"id": linha[0], "nome_arquivo": linha[1], "data": linha[2]}
    return None


def listar_importacoes(limite: int = 20):
    import pandas as pd
    with conexao(somente_leitura=True) as con:
        return pd.read_sql(
            "SELECT id, nome_arquivo, status, linhas_lidas, linhas_gravadas, "
            "data_recebimento, mensagem FROM controle_importacao ORDER BY id DESC LIMIT ?",
            con, params=(limite,),
        )
