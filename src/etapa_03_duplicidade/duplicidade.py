"""ETAPA 3 — VERIFICAÇÃO DE DUPLICIDADE (Hash do Arquivo)

Calcula a "impressão digital" (SHA-256) do CONTEÚDO do arquivo.
Mesmo que o arquivo seja renomeado, se o conteúdo for igual o hash é igual.
"""
import hashlib
from pathlib import Path

from src.comum import logger
from src.etapa_02_controle_importacao import controle

ALGORITMO = "sha256"   # pode trocar por "md5", "sha1"...


def calcular_hash(arquivo: Path) -> str:
    h = hashlib.new(ALGORITMO)
    with open(arquivo, "rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()


def verificar(arquivo: Path, importacao_id: int) -> tuple[bool, str, dict | None]:
    """Devolve (é_duplicado, hash, importação_anterior)."""
    hash_arquivo = calcular_hash(arquivo)
    controle.atualizar(importacao_id, hash_arquivo=hash_arquivo)
    logger.info(f"Hash {ALGORITMO}: {hash_arquivo[:16]}...")

    anterior = controle.buscar_por_hash(hash_arquivo, ignorar_id=importacao_id)
    if anterior:
        logger.aviso(
            f"ARQUIVO JÁ EXISTE → igual à importação nº {anterior['id']} "
            f"('{anterior['nome_arquivo']}' em {anterior['data']}). NÃO SERÁ PROCESSADO."
        )
        return True, hash_arquivo, anterior
    logger.info("ARQUIVO NOVO → iniciar processo")
    return False, hash_arquivo, None
