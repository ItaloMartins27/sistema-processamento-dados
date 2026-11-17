"""Fluxograma completo — da pasta de entrada até ao banco e ao painel."""
import shutil

from config import configuracoes as cfg
from src import pipeline
from src.comum import editor_dados
from src.etapa_02_controle_importacao import controle


def test_fluxo_completo_com_exemplos(com_exemplos):
    tabelas = {t["nome"]: t for t in editor_dados.listar_tabelas()}
    for area in ("dados_vendas", "dados_estoque", "dados_dispositivos_tecnologicos"):
        assert tabelas[area]["total"] > 0, f"{area} ficou vazia"
    assert tabelas["dados_dispositivos_tecnologicos"]["rotulo"] == "Dispositivos tecnológicos"   # área criada pelo ficheiro
    assert not any(cfg.PASTAS["entrada"].iterdir())           # ficheiros saíram da entrada
    assert any(cfg.PASTAS["processados"].iterdir())
    assert any(cfg.PASTAS["saida_txt"].iterdir())             # etapa 8: exportação TXT
    assert (cfg.PASTAS["saida_dashboard"] / "index.html").exists()   # etapa 11


def test_ficheiro_repetido_e_ignorado_mesmo_com_outro_nome(com_exemplos):
    original = next(cfg.PASTAS["processados"].glob("*.csv"))
    shutil.copy(original, cfg.PASTAS["entrada"] / "nome_diferente.csv")
    antes = sum(t["total"] for t in editor_dados.listar_tabelas() if t["editavel"])

    execucao = pipeline.executar()

    assert [a.status for a in execucao.arquivos] == ["duplicado"]
    assert sum(t["total"] for t in editor_dados.listar_tabelas() if t["editavel"]) == antes
    assert (cfg.PASTAS["duplicados"] / "nome_diferente.csv").exists()


def test_ficheiro_estragado_vai_para_erros_sem_parar_os_outros(ambiente):
    (cfg.PASTAS["entrada"] / "estragado.xlsx").write_bytes(b"isto nao e um excel")
    (cfg.PASTAS["entrada"] / "bom.csv").write_text("produto;quantidade\nCimento;5\n", encoding="utf-8")

    execucao = pipeline.executar()

    estados = {a.arquivo.name: a.status for a in execucao.arquivos}
    assert estados == {"bom.csv": "processado", "estragado.xlsx": "erro"}
    assert (cfg.PASTAS["erros"] / "estragado.xlsx").exists()
    assert set(controle.listar_importacoes(10)["status"]) == {"processado", "erro"}
