"""Editar a base de dados: regras, histórico e desfazer."""
import pytest

from src.comum import editor_dados as ed
from src.etapa_09_historico import historico


def _primeiro(tabela):
    return ed.ler_tabela(tabela)["linhas"][0]


def test_editar_converte_numeros_e_regista_no_historico(com_exemplos):
    linha = _primeiro("dados_vendas")
    novo = ed.atualizar_registo("dados_vendas", linha["_rowid"], {"valor_total": "1.234,50 €"})
    assert novo["valor_total"] == 1234.5
    ultimo = historico.listar(1).iloc[0]
    assert ultimo["tipo_evento"] == "edicao_manual" and '"acao": "alterar"' in ultimo["detalhe"]


def test_numero_invalido_da_erro_claro(com_exemplos):
    linha = _primeiro("dados_vendas")
    with pytest.raises(ValueError, match="só aceita números"):
        ed.atualizar_registo("dados_vendas", linha["_rowid"], {"valor_total": "abc"})


def test_tabelas_de_auditoria_estao_protegidas(com_exemplos):
    with pytest.raises(ValueError, match="auditoria"):
        ed.atualizar_registo("historico", 1, {"detalhe": "x"})
    with pytest.raises(ValueError, match="auditoria"):
        ed.executar_sql("DELETE FROM historico")
    with pytest.raises(ValueError, match="uma instrução de cada vez"):
        ed.executar_sql("SELECT 1; DROP TABLE dados_vendas")


def test_desfazer_repoe_textos_vazios_tal_como_estavam(com_exemplos):
    linha = _primeiro("dados_estoque")
    _, hid = ed._atualizar("dados_estoque", linha["_rowid"], {"outlier_colunas": "x"}, "teste")
    ed.desfazer(hid)
    assert _primeiro("dados_estoque") == linha


def test_desfazer_alteracao(com_exemplos):
    linha = _primeiro("dados_vendas")
    _, hid = ed._atualizar("dados_vendas", linha["_rowid"], {"cliente": "Outro"}, "teste")
    ed.desfazer(hid)
    assert _primeiro("dados_vendas")["cliente"] == linha["cliente"]
    with pytest.raises(ValueError, match="já foi desfeita"):
        ed.desfazer(hid)


def test_desfazer_apagar_repoe_o_mesmo_registo(com_exemplos):
    linha = _primeiro("dados_estoque")
    _, hid = ed._apagar("dados_estoque", linha["_rowid"], "teste")
    assert all(l["_rowid"] != linha["_rowid"] for l in ed.ler_tabela("dados_estoque")["linhas"])
    ed.desfazer(hid)
    assert _primeiro("dados_estoque") == linha


def test_desfazer_inserir_apaga_o_novo_registo(com_exemplos):
    total = ed.ler_tabela("dados_estoque")["total"]
    novo, hid = ed._inserir("dados_estoque", {"descricao": "Teste"}, "teste")
    assert novo["arquivo_origem"] == "inserção manual"          # colunas de controlo automáticas
    ed.desfazer(hid)
    assert ed.ler_tabela("dados_estoque")["total"] == total


def test_sql_nao_pode_ser_desfeito(com_exemplos):
    r = ed.executar_sql("UPDATE dados_vendas SET cliente = cliente")
    with pytest.raises(ValueError, match="SQL"):
        ed.desfazer(r["historico_id"])
