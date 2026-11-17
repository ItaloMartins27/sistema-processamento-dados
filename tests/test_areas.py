"""Áreas criadas a partir dos ficheiros (não são fixas)."""
import pandas as pd

from config import configuracoes as cfg
from src import pipeline
from src.comum import areas
from src.comum import editor_dados as ed


def _ficheiro(nome, **colunas):
    pd.DataFrame(colunas).to_csv(cfg.PASTAS["entrada"] / nome, sep=";", index=False)


def test_nome_do_ficheiro_vira_nome_da_area(ambiente):
    assert areas.area_do_nome("dispositivos_tecnologicos_jan2026.xlsx") == ("dispositivos_tecnologicos", "Dispositivos tecnológicos")
    assert areas.area_do_nome("Teclados e Ratos - Novembro 2026.csv") == ("teclados_e_ratos", "Teclados e ratos")
    assert areas.area_do_nome("relatorio_final_2026.xlsx") is None          # o nome não diz o assunto


def test_ficheiro_de_assunto_novo_cria_a_sua_area(ambiente):
    _ficheiro("teclados_e_ratos.csv", produto=["Teclado", "Rato"], quantidade=[3, 5])
    pipeline.executar()
    tabelas = {t["nome"]: t["rotulo"] for t in ed.listar_tabelas()}
    assert tabelas["dados_teclados_e_ratos"] == "Teclados e ratos"


def test_meses_diferentes_vao_para_a_mesma_area(ambiente):
    _ficheiro("dispositivos_outubro.csv", produto=["Monitor"], quantidade=[1])
    _ficheiro("dispositivos_novembro.csv", produto=["Webcam"], quantidade=[2])
    pipeline.executar()
    assert ed.ler_tabela("dados_dispositivos")["total"] == 2


def test_funciona_sem_nenhuma_area_configurada(ambiente, monkeypatch):
    monkeypatch.setattr(cfg, "CATEGORIAS", {})
    _ficheiro("frota_veiculos.csv", matricula=["AA-00-BB"], km=[120000])
    pipeline.executar()
    assert ed.ler_tabela("dados_frota_veiculos")["rotulo"] == "Frota veículos"


def test_coluna_categoria_com_valores_novos_cria_areas(ambiente):
    _ficheiro("misto.csv", produto=["Rato", "Cadeira"], categoria=["Periféricos", "Mobiliário"])
    pipeline.executar()
    rotulos = {t["rotulo"] for t in ed.listar_tabelas()}
    assert {"Periféricos", "Mobiliário"} <= rotulos


def test_renomear_area_muda_so_o_nome(ambiente):
    _ficheiro("teclados.csv", produto=["Teclado"], quantidade=[1])
    pipeline.executar()
    ed.renomear_area("teclados", "Periféricos")
    assert ed.ler_tabela("dados_teclados")["rotulo"] == "Periféricos"
    _ficheiro("teclados_dezembro.csv", produto=["Teclado sem fios"], quantidade=[4])
    pipeline.executar()                                              # continua a ir para a mesma área
    assert ed.ler_tabela("dados_teclados")["total"] == 2
