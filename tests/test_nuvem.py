"""Base de dados na nuvem (Turso).

Os testes não usam a internet: o serviço Turso é substituído por uma imitação
que guarda numa base local e conta quantas vezes o sistema enviou (push) e
recebeu (pull). Assim verificamos que o programa sincroniza nos momentos certos.
"""
import sqlite3
import sys
import types

import pandas as pd
import pytest

from config import configuracoes as cfg
from src import pipeline
from src.comum import banco
from src.comum import editor_dados as ed


class LigacaoNuvemFalsa(sqlite3.Connection):
    envios = 0
    rececoes = 0

    def push(self):
        LigacaoNuvemFalsa.envios += 1

    def pull(self):
        LigacaoNuvemFalsa.rececoes += 1
        return False


@pytest.fixture
def nuvem(ambiente, monkeypatch):
    def connect(caminho, remote_url, auth_token, **_):
        assert remote_url.startswith("libsql://") and auth_token == "chave-de-teste"
        return sqlite3.connect(caminho, factory=LigacaoNuvemFalsa, check_same_thread=False)

    turso = types.ModuleType("turso")
    turso.Error = sqlite3.Error
    turso.sync = types.SimpleNamespace(connect=connect)
    monkeypatch.setitem(sys.modules, "turso", turso)
    monkeypatch.setitem(sys.modules, "turso.sync", turso.sync)
    LigacaoNuvemFalsa.envios = LigacaoNuvemFalsa.rececoes = 0

    def ligar():
        monkeypatch.setenv("TURSO_DATABASE_URL", "libsql://empresa-teste.turso.io")
        monkeypatch.setenv("TURSO_AUTH_TOKEN", "chave-de-teste")
        banco.inicializar_banco()
    yield ligar
    if banco._nuvem["ligacao"] is not None:
        banco._nuvem["ligacao"].close()
    banco._nuvem.update(ligacao=None, por_enviar=False, erro=None)


def _vendas(nome, ids):
    pd.DataFrame({"id_venda": ids, "valor": [10] * len(ids)}).to_csv(cfg.PASTAS["entrada"] / nome, sep=";", index=False)


def test_sem_env_fica_local(ambiente, monkeypatch):
    monkeypatch.delenv("TURSO_DATABASE_URL", raising=False)
    assert banco.estado_nuvem()["modo"] == "local"


def test_processar_guarda_na_nuvem(nuvem):
    nuvem()
    _vendas("vendas_jan.csv", [1, 2, 3])
    pipeline.executar()
    assert LigacaoNuvemFalsa.rececoes >= 1                     # ao ligar recebe as novidades
    assert LigacaoNuvemFalsa.envios >= 1                       # no fim envia
    assert banco.caminho_replica().exists()                     # cópia local da base na nuvem
    assert ed.ler_tabela("dados_vendas")["total"] == 3
    estado = banco.estado_nuvem()
    assert estado["modo"] == "nuvem" and estado["base"] == "empresa-teste" and not estado["por_enviar"]


def test_leitura_nao_altera_e_escrita_volta_a_funcionar(nuvem):
    nuvem()
    with pytest.raises(sqlite3.Error):
        with banco.conexao(somente_leitura=True) as con:
            con.execute("CREATE TABLE x (a)")
    with banco.conexao() as con:                               # depois da leitura, escrever funciona
        con.execute("CREATE TABLE y (a)")
    assert banco.estado_nuvem()["por_enviar"]


def test_passar_base_local_para_a_nuvem(nuvem, monkeypatch):
    _vendas("vendas_local.csv", [1, 2, 3, 4])
    pipeline.executar()                                        # ainda em modo local
    assert ed.ler_tabela("dados_vendas")["total"] == 4

    nuvem()
    copiadas = banco.migrar_local_para_nuvem()

    assert copiadas["dados_vendas"] == 4
    assert ed.ler_tabela("dados_vendas")["total"] == 4         # agora lido da nuvem
    assert "não copiada" in banco.migrar_local_para_nuvem()["dados_vendas"]   # nunca duplica
