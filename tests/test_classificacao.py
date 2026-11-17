"""Etapa 6 — classificação por área (Construção / Vendas / Estoque / Outros)."""
import pandas as pd

from config import configuracoes as cfg
from src.etapa_06_classificacao import classificador


def test_modo_ficheiro_mantem_o_ficheiro_inteiro_numa_area(monkeypatch):
    """Um relatório de vendas que vende cimento fica TODO em Vendas (bom para análise)."""
    monkeypatch.setattr(cfg, "CLASSIFICAR_POR", "ficheiro")
    df = pd.DataFrame({"produto": ["Cimento 25kg", "Tinta 5L", "Lote parafusos"]})
    grupos = classificador.classificar(df, "vendas_dezembro.xlsx")
    assert list(grupos) == ["vendas"] and len(grupos["vendas"]) == 3


def test_modo_ficheiro_sem_pista_no_nome_usa_o_assunto_mais_frequente(monkeypatch):
    monkeypatch.setattr(cfg, "CLASSIFICAR_POR", "ficheiro")
    df = pd.DataFrame({"descricao": ["Cimento para obra", "Tijolo", "Areia fina", "Fatura nº 3"]})
    assert list(classificador.classificar(df, "relatorio.xlsx")) == ["construcao"]


def test_modo_linha_classifica_cada_linha(monkeypatch):
    monkeypatch.setattr(cfg, "CLASSIFICAR_POR", "linha")
    df = pd.DataFrame({"descricao": ["Cimento 25kg para obra", "Fatura de venda ao cliente", "xyz sem pistas"]})
    grupos = classificador.classificar(df, "ficheiro.csv")
    assert {"construcao", "vendas", cfg.CATEGORIA_PADRAO} <= set(grupos)
    assert sum(len(g) for g in grupos.values()) == 3          # nenhuma linha se perde


def test_coluna_categoria_do_ficheiro_tem_prioridade():
    df = pd.DataFrame({"descricao": ["Cimento", "Venda"], cfg.COLUNA_CATEGORIA: ["Estoque", "Vendas"]})
    grupos = classificador.classificar(df, "obra.csv")
    assert set(grupos) == {"estoque", "vendas"}
