"""Situações reais de uma empresa: Excel com várias folhas, linhas repetidas entre
ficheiros e descarregar a tabela completa."""
import pandas as pd

from config import configuracoes as cfg
from src import pipeline
from src.comum import editor_dados as ed


def _vendas(ids):
    return pd.DataFrame({"ID Venda": ids, "Cliente": [f"Cliente {i}" for i in ids],
                         "Valor Total (€)": [f"{i * 10},50" for i in ids]})


def test_excel_com_varias_folhas_le_todas(ambiente):
    with pd.ExcelWriter(cfg.PASTAS["entrada"] / "vendas_2026.xlsx") as excel:
        _vendas([1, 2, 3]).to_excel(excel, sheet_name="Janeiro", index=False)
        _vendas([4, 5]).to_excel(excel, sheet_name="Fevereiro", index=False)
        pd.DataFrame().to_excel(excel, sheet_name="Notas", index=False)     # folha vazia: ignorada

    pipeline.executar()

    tabela = ed.ler_tabela("dados_vendas")
    assert tabela["total"] == 5
    assert {l["folha_origem"] for l in tabela["linhas"]} == {"Janeiro", "Fevereiro"}


def test_linhas_repetidas_entre_ficheiros_nao_sao_gravadas_duas_vezes(ambiente):
    _vendas([1, 2, 3]).to_csv(cfg.PASTAS["entrada"] / "vendas_outubro.csv", sep=";", index=False)
    pipeline.executar()
    _vendas([3, 4]).to_csv(cfg.PASTAS["entrada"] / "vendas_novembro.csv", sep=";", index=False)  # a venda 3 repete

    execucao = pipeline.executar()

    ficheiro = execucao.arquivos[0]
    assert (ficheiro.linhas_gravadas, ficheiro.linhas_repetidas) == (1, 1)
    assert ed.ler_tabela("dados_vendas")["total"] == 4
    assert "já existiam" in ficheiro.mensagem


def test_repetidas_podem_ser_permitidas(ambiente, monkeypatch):
    monkeypatch.setattr(cfg, "DUPLICADOS_ENTRE_FICHEIROS", "permitir")
    _vendas([1, 2]).to_csv(cfg.PASTAS["entrada"] / "vendas_a.csv", sep=";", index=False)
    pipeline.executar()
    _vendas([2]).to_csv(cfg.PASTAS["entrada"] / "vendas_b.csv", sep=";", index=False)
    pipeline.executar()
    assert ed.ler_tabela("dados_vendas")["total"] == 3


def test_descarregar_traz_a_tabela_completa(ambiente):
    _vendas(list(range(1, 3001))).to_csv(cfg.PASTAS["entrada"] / "vendas_grandes.csv", sep=";", index=False)
    pipeline.executar()

    csv = b"".join(ed.exportar_csv("dados_vendas")).decode("utf-8")
    linhas = csv.strip().split("\r\n")
    assert csv.startswith("\ufeffnº;")                       # BOM para o Excel abrir com acentos
    assert len(linhas) == 1 + 3000                             # cabeçalho + TODAS as linhas (não só 2000)
    assert "10,5" in linhas[1]                                 # decimais com vírgula

    filtrado = b"".join(ed.exportar_csv("dados_vendas", pesquisa="Cliente 2999")).decode("utf-8")
    assert len(filtrado.strip().split("\r\n")) == 2
