"""ETAPA 1 — NOVOS ARQUIVOS → PASTA DE ENTRADA

Procura arquivos novos em dados/entrada/. Os arquivos podem vir de qualquer
lado: copiados à mão, exportados do Power Query, de um sistema, etc.
"""
import shutil
from pathlib import Path

from config import configuracoes as cfg
from src.comum import logger


def preparar_pastas() -> None:
    for pasta in cfg.PASTAS.values():
        pasta.mkdir(parents=True, exist_ok=True)


def listar_novos_arquivos() -> list[Path]:
    pasta = cfg.PASTAS["entrada"]
    arquivos, ignorados = [], []
    for item in sorted(pasta.iterdir()):
        if not item.is_file() or item.name.startswith("."):
            continue
        if item.suffix.lower() in cfg.EXTENSOES_ACEITAS:
            arquivos.append(item)
        else:
            ignorados.append(item.name)

    logger.info(f"Pasta de entrada: {pasta}")
    logger.info(f"{len(arquivos)} arquivo(s) encontrado(s): {[a.name for a in arquivos]}")
    if ignorados:
        logger.aviso(f"Ignorados (extensão não aceite): {ignorados}")
    return arquivos


def mover_arquivo(arquivo: Path, destino: str) -> Path | None:
    """Move o arquivo para dados/<destino>/ (processados, duplicados ou erros)."""
    if not cfg.MOVER_ARQUIVOS_APOS_PROCESSO:
        return None
    pasta = cfg.PASTAS[destino]
    pasta.mkdir(parents=True, exist_ok=True)
    alvo = pasta / arquivo.name
    contador = 1
    while alvo.exists():  # não sobrescreve: arquivo_1.csv, arquivo_2.csv...
        alvo = pasta / f"{arquivo.stem}_{contador}{arquivo.suffix}"
        contador += 1
    shutil.move(str(arquivo), alvo)
    logger.info(f"Arquivo movido para {destino}/{alvo.name}")
    return alvo
