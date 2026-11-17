"""
SERVIDOR LOCAL DO PAINEL

  python main.py painel          → modo CONSULTA: qualquer pessoa vê, ninguém altera
  python main.py painel --dev    → modo DESENVOLVEDOR: pode editar a base no próprio painel

Nos dois modos é possível arrastar ficheiros para o painel: são guardados em
dados/entrada/ e tratados pelo fluxograma completo, com o progresso mostrado
ao vivo (pode desligar isto para o cliente em config → DASHBOARD).

Segurança:
  - Só aceita ligações deste computador (127.0.0.1), nunca da rede.
  - Qualquer envio (ficheiros ou alterações) exige um código secreto (token) criado
    de novo cada vez que o servidor arranca e que só existe dentro da página aberta.
    Outro site não o conhece.
  - Editar, apagar, SQL e desfazer só funcionam no modo desenvolvedor.
  - O ficheiro saida/dashboard/index.html (o que se envia ao cliente) é sempre só de consulta.
"""
import json
import secrets
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from config import configuracoes as cfg
from src.comum import banco, editor_dados, logger
from src.etapa_01_entrada import entrada
from src.etapa_11_dashboard import dashboard

ACOES_DEV = {"editar", "inserir", "apagar", "sql", "desfazer"}


class Processamento:
    """Corre o fluxograma numa thread e guarda o progresso para o painel ir mostrando."""

    def __init__(self):
        self.trinco = threading.Lock()
        self.a_correr = False
        self.eventos: list[dict] = []
        self.resultado: list[dict] | None = None
        self.erro: str | None = None

    def estado(self) -> dict:
        with self.trinco:
            return {"a_correr": self.a_correr, "eventos": list(self.eventos),
                    "resultado": self.resultado, "erro": self.erro}

    def _ouvir(self, tipo, numero, texto):
        with self.trinco:
            if tipo == "etapa":
                self.eventos.append({"etapa": str(numero), "titulo": texto})
            elif texto.startswith("ARQUIVO: "):
                self.eventos.append({"arquivo": texto.removeprefix("ARQUIVO: ")})

    def iniciar(self) -> bool:
        with self.trinco:
            if self.a_correr:
                return False
            self.a_correr, self.eventos, self.resultado, self.erro = True, [], None, None
        threading.Thread(target=self._correr, daemon=True).start()
        return True

    def _correr(self):
        from src import pipeline          # importado aqui para evitar ciclos
        logger.ouvir(self._ouvir)
        try:
            execucao = pipeline.executar()
            resultado = [{"arquivo": a.arquivo.name, "status": a.status, "mensagem": a.mensagem,
                          "linhas_lidas": a.linhas_lidas, "linhas_gravadas": a.linhas_gravadas,
                          "linhas_repetidas": a.linhas_repetidas}
                         for a in execucao.arquivos]
            with self.trinco:
                self.resultado = resultado
        except Exception as e:            # nunca deixa o painel "pendurado"
            with self.trinco:
                self.erro = f"{type(e).__name__}: {e}"
        finally:
            logger.deixar_de_ouvir(self._ouvir)
            with self.trinco:
                self.a_correr = False


def _criar_handler(modo_dev: bool, token: str, porta: int, processamento: Processamento | None = None):
    processamento = processamento or Processamento()
    pode_importar = modo_dev or cfg.DASHBOARD.get("importar_no_modo_consulta", True)
    tamanho_maximo = int(cfg.DASHBOARD.get("tamanho_maximo_mb", 50)) * 1024 * 1024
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
                    banco.receber_da_nuvem()              # traz o que mudou noutros computadores
                    html = dashboard.gerar_html(modo="dev" if modo_dev else "leitura",
                                                token=token, api=True)
                    return self._enviar(200, html.encode("utf-8"), "text/html; charset=utf-8")
                if url.path == "/api/tabela":
                    nome = parse_qs(url.query).get("nome", [""])[0]
                    return self._json(200, {"ok": True, "tabela": editor_dados.ler_tabela(nome)})
                if url.path == "/api/base":
                    return self._json(200, {"ok": True, "base": editor_dados.ler_base()})
                if url.path == "/api/exportar":
                    q = parse_qs(url.query)
                    nome = q.get("tabela", [""])[0]
                    partes = editor_dados.exportar_csv(nome, q.get("pesquisa", [""])[0], q.get("so_atencao", ["0"])[0] == "1")
                    primeiro = next(partes)              # valida a tabela antes de responder 200
                    self.send_response(200)
                    self.send_header("Content-Type", "text/csv; charset=utf-8")
                    self.send_header("Content-Disposition", f'attachment; filename="{nome}_{datetime.now():%Y-%m-%d}.csv"')
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(primeiro)
                    for bocado in partes:
                        self.wfile.write(bocado)
                    return
                if url.path == "/api/nuvem":
                    return self._json(200, {"ok": True, "nuvem": banco.estado_nuvem()})
                if url.path == "/api/historico":
                    return self._json(200, {"ok": True, "historico": editor_dados.ler_tabela("historico", 60)["linhas"]})
                if url.path == "/api/progresso":
                    return self._json(200, {"ok": True, **processamento.estado()})
                return self._json(404, {"ok": False, "erro": "Página não encontrada."})
            except (ValueError, *banco.ERROS_BANCO) as e:
                return self._json(400, {"ok": False, "erro": str(e)})

        def do_POST(self):
            if not self._host_ok():
                return self._json(403, {"ok": False, "erro": "Acesso não permitido."})
            if not secrets.compare_digest(self.headers.get("X-Token", ""), token):
                return self._json(403, {"ok": False, "erro": "Pedido não autorizado."})
            acao = urlparse(self.path).path.removeprefix("/api/")
            if acao in ACOES_DEV and not modo_dev:
                return self._json(403, {"ok": False, "erro": "Modo de consulta: as alterações estão desativadas."})
            if acao in ("enviar", "processar") and not pode_importar:
                return self._json(403, {"ok": False, "erro": "A importação de ficheiros está desligada no modo de consulta."})
            try:
                tamanho = int(self.headers.get("Content-Length", 0))
                if tamanho > tamanho_maximo:
                    return self._json(413, {"ok": False, "erro": f"Ficheiro demasiado grande (máximo {tamanho_maximo // 1048576} MB)."})
                bruto = self.rfile.read(tamanho)
                if acao == "enviar":           # o corpo é o próprio ficheiro
                    if processamento.estado()["a_correr"]:
                        return self._json(409, {"ok": False, "erro": "Aguarde: ainda há ficheiros a ser tratados."})
                    alvo = entrada.receber_ficheiro(unquote(self.headers.get("X-Nome-Ficheiro", "")), bruto)
                    return self._json(200, {"ok": True, "nome": alvo.name})
                if acao == "nuvem":                   # botão "Guardar agora"
                    banco.enviar_para_nuvem(forcar=True)
                    banco.receber_da_nuvem()
                    return self._json(200, {"ok": True, "nuvem": banco.estado_nuvem()})
                if acao == "processar":
                    if not processamento.iniciar():
                        return self._json(409, {"ok": False, "erro": "Já está a decorrer um tratamento."})
                    return self._json(200, {"ok": True})
                corpo = json.loads(bruto or b"{}")
                origem = "dashboard"
                if acao == "editar":
                    linha, hid = editor_dados._atualizar(corpo["tabela"], int(corpo["registo"]), corpo["alteracoes"], origem)
                    resposta = {"ok": True, "linha": linha, "historico_id": hid}
                elif acao == "inserir":
                    linha, hid = editor_dados._inserir(corpo["tabela"], corpo["valores"], origem)
                    resposta = {"ok": True, "linha": linha, "historico_id": hid}
                elif acao == "apagar":
                    _, hid = editor_dados._apagar(corpo["tabela"], int(corpo["registo"]), origem)
                    resposta = {"ok": True, "historico_id": hid}
                elif acao == "desfazer":
                    resposta = {"ok": True, **editor_dados.desfazer(int(corpo["historico_id"]), origem)}
                elif acao == "sql":
                    resposta = {"ok": True, "resultado": editor_dados.executar_sql(corpo["sql"], origem)}
                else:
                    return self._json(404, {"ok": False, "erro": "Ação desconhecida."})
                logger.info(f"[painel] {acao} ✔ {corpo.get('tabela', '')} {corpo.get('registo', '')}".rstrip())
                threading.Thread(target=banco.enviar_para_nuvem, daemon=True).start()   # guarda na nuvem
                return self._json(200, resposta)
            except (ValueError, KeyError, TypeError, json.JSONDecodeError, *banco.ERROS_BANCO) as e:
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
    nuvem = banco.estado_nuvem()
    logger.info("☁ Base de dados na nuvem (Turso) — tudo o que mudar é guardado online"
                if nuvem["modo"] == "nuvem" else "Base de dados local (banco/sistema.db) — para guardar na nuvem veja o README")
    if nuvem["modo"] == "nuvem":
        def enviar_de_tempos_a_tempos(parar=threading.Event()):
            while not parar.wait(int(cfg.NUVEM.get("enviar_a_cada_segundos", 30))):
                banco.enviar_para_nuvem()
        threading.Thread(target=enviar_de_tempos_a_tempos, daemon=True).start()
    if abrir:
        threading.Timer(0.8, webbrowser.open, [url]).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        logger.info("Painel fechado.")
    finally:
        servidor.server_close()
        if banco.enviar_para_nuvem():
            logger.info("☁ Últimas alterações guardadas na nuvem.")
