"""
SERVIDOR LOCAL DO PAINEL

  python main.py painel          → modo CONSULTA: qualquer pessoa vê, ninguém altera
  python main.py painel --dev    → modo DESENVOLVEDOR: pode editar a base no próprio painel

Segurança:
  - Só aceita ligações deste computador (127.0.0.1), nunca da rede.
  - As alterações exigem um código secreto (token) criado de novo cada vez que o
    servidor arranca e que só existe dentro da página aberta. Outro site não o conhece.
  - O ficheiro saida/dashboard/index.html (o que se envia ao cliente) é sempre só de consulta.
"""
import json
import secrets
import sqlite3
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from src.comum import editor_dados, logger
from src.etapa_11_dashboard import dashboard


def _criar_handler(modo_dev: bool, token: str, porta: int):
    hosts_validos = {f"127.0.0.1:{porta}", f"localhost:{porta}"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, formato, *args):  # silencioso (o logger mostra o essencial)
            pass

        def _enviar(self, codigo: int, corpo: bytes, tipo: str):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(corpo)

        def _json(self, codigo: int, dados) -> None:
            self._enviar(codigo, json.dumps(dados, ensure_ascii=False, default=str).encode("utf-8"),
                         "application/json; charset=utf-8")

        def _host_ok(self) -> bool:
            return self.headers.get("Host", "") in hosts_validos

        def do_GET(self):
            if not self._host_ok():
                return self._json(403, {"ok": False, "erro": "Acesso não permitido."})
            url = urlparse(self.path)
            try:
                if url.path in ("/", "/index.html"):
                    html = dashboard.gerar_html(modo="dev" if modo_dev else "leitura",
                                                token=token if modo_dev else None, api=True)
                    return self._enviar(200, html.encode("utf-8"), "text/html; charset=utf-8")
                if url.path == "/api/tabela":
                    nome = parse_qs(url.query).get("nome", [""])[0]
                    return self._json(200, {"ok": True, "tabela": editor_dados.ler_tabela(nome)})
                if url.path == "/api/base":
                    return self._json(200, {"ok": True, "base": editor_dados.ler_base()})
                return self._json(404, {"ok": False, "erro": "Página não encontrada."})
            except (ValueError, sqlite3.Error) as e:
                return self._json(400, {"ok": False, "erro": str(e)})

        def do_POST(self):
            if not self._host_ok():
                return self._json(403, {"ok": False, "erro": "Acesso não permitido."})
            if not modo_dev:
                return self._json(403, {"ok": False, "erro": "Modo de consulta: as alterações estão desativadas."})
            if not secrets.compare_digest(self.headers.get("X-Token", ""), token):
                return self._json(403, {"ok": False, "erro": "Pedido não autorizado."})
            try:
                tamanho = int(self.headers.get("Content-Length", 0))
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
                acao = urlparse(self.path).path.removeprefix("/api/")
                origem = "dashboard"
                if acao == "editar":
                    linha = editor_dados.atualizar_registo(corpo["tabela"], int(corpo["registo"]), corpo["alteracoes"], origem)
                    resposta = {"ok": True, "linha": linha}
                elif acao == "inserir":
                    resposta = {"ok": True, "linha": editor_dados.inserir_registo(corpo["tabela"], corpo["valores"], origem)}
                elif acao == "apagar":
                    editor_dados.apagar_registo(corpo["tabela"], int(corpo["registo"]), origem)
                    resposta = {"ok": True}
                elif acao == "sql":
                    resposta = {"ok": True, "resultado": editor_dados.executar_sql(corpo["sql"], origem)}
                else:
                    return self._json(404, {"ok": False, "erro": "Ação desconhecida."})
                logger.info(f"[painel] {acao} ✔ {corpo.get('tabela', '')} {corpo.get('registo', '')}".rstrip())
                return self._json(200, resposta)
            except (ValueError, KeyError, TypeError, json.JSONDecodeError, sqlite3.Error) as e:
                return self._json(400, {"ok": False, "erro": str(e)})

    return Handler


def iniciar(modo_dev: bool = False, porta: int = 8000, abrir: bool = True) -> None:
    token = secrets.token_urlsafe(24)
    servidor = None
    for tentativa in range(porta, porta + 10):        # se a porta estiver ocupada, tenta a seguinte
        try:
            servidor = ThreadingHTTPServer(("127.0.0.1", tentativa), _criar_handler(modo_dev, token, tentativa))
            porta = tentativa
            break
        except OSError:
            continue
    if servidor is None:
        raise SystemExit(f"Não foi possível abrir o painel (portas {porta}–{porta + 9} ocupadas).")

    url = f"http://127.0.0.1:{porta}/"
    logger.banner("PAINEL — " + ("MODO DESENVOLVEDOR (pode editar)" if modo_dev else "MODO CONSULTA (só ver)"))
    logger.info(f"Aberto em: {url}")
    logger.info("Só este computador tem acesso. Para fechar: Ctrl+C")
    if abrir:
        threading.Timer(0.8, webbrowser.open, [url]).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        logger.info("Painel fechado.")
    finally:
        servidor.server_close()
