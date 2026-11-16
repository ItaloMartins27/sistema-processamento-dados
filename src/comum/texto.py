"""Funções de texto reutilizadas em várias etapas."""
import re
import unicodedata


def remover_acentos(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in texto if not unicodedata.combining(c))


def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos — usado para comparar palavras-chave."""
    return remover_acentos(texto).lower().strip()


def nome_coluna(texto: str) -> str:
    """'Descrição do Produto (€)' -> 'descricao_do_produto'"""
    t = normalizar(texto)
    t = re.sub(r"[^a-z0-9]+", "_", t).strip("_")
    return t or "coluna"
