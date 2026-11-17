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


def receber_ficheiro(nome: str, conteudo: bytes) -> Path:
    """Guarda em dados/entrada/ um ficheiro enviado pelo painel (arrastar e largar).

    Só aceita as extensões de EXTENSOES_ACEITAS e nunca sai da pasta de entrada.
    """
    nome = Path(nome.replace("\\", "/")).name.strip()
    if not nome or nome.startswith("."):
        raise ValueError("Nome de ficheiro inválido.")
    sufixo = Path(nome).suffix.lower()
    if sufixo not in cfg.EXTENSOES_ACEITAS:
        aceites = ", ".join(e.lstrip(".").upper() for e in cfg.EXTENSOES_ACEITAS)
        raise ValueError(f"“{nome}” não é um formato aceite. Use: {aceites}.")
    if not conteudo:
        raise ValueError(f"“{nome}” está vazio.")
    pasta = cfg.PASTAS["entrada"]
    pasta.mkdir(parents=True, exist_ok=True)
    alvo, contador = pasta / nome, 1
    while alvo.exists():
        alvo = pasta / f"{Path(nome).stem}_{contador}{sufixo}"
        contador += 1
    alvo.write_bytes(conteudo)
    logger.info(f"Ficheiro recebido pelo painel: {alvo.name}")
    return alvo
