"""
Preparação comum dos testes.

Cada teste corre numa pasta temporária própria (banco, dados, saídas), por isso
os testes NUNCA tocam nos dados reais do projeto.

Correr todos os testes:   python -m pytest
"""
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from config import configuracoes as cfg  # noqa: E402
from src.comum.banco import inicializar_banco  # noqa: E402
from src.etapa_01_entrada import entrada  # noqa: E402
from src.etapa_11_dashboard import dashboard  # noqa: E402


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    """Projeto 'vazio' numa pasta temporária, com a IA desligada (sem internet nem custos)."""
    pastas = {nome: tmp_path / caminho.relative_to(cfg.RAIZ) for nome, caminho in cfg.PASTAS.items()}
    monkeypatch.setattr(cfg, "PASTAS", pastas)
    monkeypatch.setattr(cfg, "RAIZ", tmp_path)
    monkeypatch.setattr(cfg, "BANCO_DADOS", pastas["banco"] / "sistema.db")
    monkeypatch.setattr(dashboard, "SAIDA", pastas["saida_dashboard"] / "index.html")
    monkeypatch.setitem(cfg.IA, "ativa", False)
    entrada.preparar_pastas()
    inicializar_banco()
    return tmp_path


@pytest.fixture
def com_exemplos(ambiente):
    """Projeto já com os ficheiros de exemplo processados."""
    from exemplos.gerar_dados_exemplo import gerar
    from src import pipeline
    gerar()
    pipeline.executar()
    return ambiente
