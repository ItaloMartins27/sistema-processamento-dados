"""Servidor do painel: segurança, importação por arrastar e desfazer."""
import json
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError

import pytest

from src.comum import editor_dados as ed
from src.etapa_11_dashboard import servidor

TOKEN = "token-de-teste"


@pytest.fixture
def painel(com_exemplos):
    """Arranca um servidor por modo, numa porta livre, e devolve uma função para fazer pedidos."""
    abertos = []

    def abrir(modo_dev):
        http = ThreadingHTTPServer(("127.0.0.1", 0), None)
        porta = http.server_address[1]
        http.RequestHandlerClass = servidor._criar_handler(modo_dev, TOKEN, porta)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        abertos.append(http)

        def pedido(caminho, corpo=None, token=TOKEN, host=None, cabecalhos=None):
            dados = corpo if isinstance(corpo, bytes) or corpo is None else json.dumps(corpo).encode()
            req = urllib.request.Request(f"http://127.0.0.1:{porta}{caminho}", data=dados,
                                         method="POST" if corpo is not None else "GET")
            req.add_header("X-Token", token)
            if host:
                req.add_header("Host", host)
            for k, v in (cabecalhos or {}).items():
                req.add_header(k, v)
            try:
                with urllib.request.urlopen(req) as r:
                    return r.status, r.read()
            except HTTPError as e:
                return e.code, e.read()
        return pedido

    yield abrir
    for http in abertos:
        http.shutdown()
        http.server_close()


def _json(resposta):
    return json.loads(resposta[1])


def test_pagina_abre_e_traz_os_dados(painel):
    estado, html = painel(False)("/")
    assert estado == 200 and b"/*__DADOS__*/null" not in html


def test_pedidos_sem_token_ou_de_outro_site_sao_recusados(painel):
    pedido = painel(True)
    assert pedido("/api/editar", {}, token="errado")[0] == 403
    assert pedido("/", host="site-malicioso.com")[0] == 403


def test_modo_consulta_nao_deixa_alterar(painel):
    pedido = painel(False)
    linha = ed.ler_tabela("dados_vendas")["linhas"][0]
    estado, corpo = pedido("/api/editar", {"tabela": "dados_vendas", "registo": linha["_rowid"], "alteracoes": {"cliente": "X"}})
    assert estado == 403 and "consulta" in json.loads(corpo)["erro"]


def test_editar_e_desfazer_pelo_painel(painel):
    pedido = painel(True)
    linha = ed.ler_tabela("dados_vendas")["linhas"][0]
    r = _json(pedido("/api/editar", {"tabela": "dados_vendas", "registo": linha["_rowid"], "alteracoes": {"cliente": "Novo"}}))
    assert r["ok"] and r["linha"]["cliente"] == "Novo"
    assert _json(pedido("/api/desfazer", {"historico_id": r["historico_id"]}))["ok"]
    assert ed.ler_tabela("dados_vendas")["linhas"][0]["cliente"] == linha["cliente"]


def test_arrastar_ficheiro_trata_e_mostra_as_etapas(painel):
    pedido = painel(False)        # o cliente (modo consulta) também pode importar
    csv = "produto;quantidade;valor\nCimento;5;10\nTijolo;100;2\n".encode()
    assert pedido("/api/enviar", csv, cabecalhos={"X-Nome-Ficheiro": "novo%20ficheiro.csv"})[0] == 200
    assert pedido("/api/processar", {})[0] == 200

    for _ in range(100):
        estado = _json(pedido("/api/progresso"))
        if not estado["a_correr"]:
            break
        time.sleep(0.1)

    assert estado["resultado"] == [{"arquivo": "novo ficheiro.csv", "status": "processado", "mensagem": "ok",
                                    "linhas_lidas": 2, "linhas_gravadas": 2, "linhas_repetidas": 0}]
    etapas = [e["etapa"] for e in estado["eventos"] if "etapa" in e]
    assert etapas[:7] == ["1", "2", "3", "4", "5", "6", "7"] and "11" in etapas


def test_formatos_nao_aceites_e_nomes_perigosos_sao_recusados(painel):
    pedido = painel(False)
    assert pedido("/api/enviar", b"x", cabecalhos={"X-Nome-Ficheiro": "virus.exe"})[0] == 400
    estado, _ = pedido("/api/enviar", b"a;b\n1;2\n", cabecalhos={"X-Nome-Ficheiro": "..%2F..%2Fescapar.csv"})
    assert estado == 200                                     # guardado só com o nome, dentro da entrada
    from config import configuracoes as cfg
    assert (cfg.PASTAS["entrada"] / "escapar.csv").exists()


def test_descarregar_pelo_painel_traz_tudo(painel):
    pedido = painel(False)
    estado, corpo = pedido("/api/exportar?tabela=dados_vendas")
    total = ed.ler_tabela("dados_vendas")["total"]
    assert estado == 200 and len(corpo.decode("utf-8").strip().split("\r\n")) == total + 1
    assert pedido("/api/exportar?tabela=nao_existe")[0] == 400
