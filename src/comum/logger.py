"""Registo (log) do sistema: mostra no ecrã o que está a ser feito e guarda em logs/."""
import logging
from datetime import datetime

from config import configuracoes as cfg

_logger = None
_ouvintes = []   # funções avisadas a cada etapa (ex.: o painel mostra o progresso ao vivo)


def ouvir(funcao) -> None:
    """Regista uma função chamada com (tipo, texto) sempre que começa uma etapa ou um ficheiro."""
    _ouvintes.append(funcao)


def deixar_de_ouvir(funcao) -> None:
    if funcao in _ouvintes:
        _ouvintes.remove(funcao)


def _avisar(tipo: str, numero, texto: str) -> None:
    for funcao in list(_ouvintes):
        try:
            funcao(tipo, numero, texto)
        except Exception:
            pass


def obter_logger() -> logging.Logger:
    global _logger
    if _logger:
        return _logger
    cfg.PASTAS["logs"].mkdir(parents=True, exist_ok=True)
    arquivo_log = cfg.PASTAS["logs"] / f"execucao_{datetime.now():%Y-%m-%d}.log"

    _logger = logging.getLogger("sistema")
    _logger.setLevel(logging.INFO)
    _logger.propagate = False

    tela = logging.StreamHandler()
    tela.setFormatter(logging.Formatter("%(message)s"))
    ficheiro = logging.FileHandler(arquivo_log, encoding="utf-8")
    ficheiro.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))

    _logger.addHandler(tela)
    _logger.addHandler(ficheiro)
    return _logger


def titulo_etapa(numero, titulo: str) -> None:
    """Mostra um cabeçalho de etapa, ex.: [ETAPA 3] Verificação de Duplicidade."""
    obter_logger().info(f"\n  ▶ [ETAPA {numero}] {titulo}")
    _avisar("etapa", numero, titulo)


def info(msg: str) -> None:
    obter_logger().info(f"      • {msg}")


def aviso(msg: str) -> None:
    obter_logger().warning(f"      ⚠ {msg}")


def erro(msg: str) -> None:
    obter_logger().error(f"      ✖ {msg}")


def banner(texto: str) -> None:
    linha = "=" * 64
    obter_logger().info(f"\n{linha}\n  {texto}\n{linha}")
    _avisar("banner", None, texto)
