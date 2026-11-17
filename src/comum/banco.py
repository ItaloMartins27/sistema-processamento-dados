"""
Ligação ao banco de dados SQL — o ÚNICO sítio do sistema que sabe onde está a base.

Dois modos (escolhidos sozinhos):

  LOCAL  (padrão) → SQLite num ficheiro: banco/sistema.db
  NUVEM  (Turso)  → a base vive na internet (Turso Cloud). Se o computador se
                    desligar ou avariar, nada se perde: noutro computador os
                    dados estão lá. Liga-se escrevendo no ficheiro .env:

                        TURSO_DATABASE_URL=libsql://<a-sua-base>.turso.io
                        TURSO_AUTH_TOKEN=<a-sua-chave>

  No modo nuvem o sistema trabalha numa cópia local (banco/nuvem.db) — rápido e
  funciona sem internet — e sincroniza com a nuvem:
    - ao arrancar recebe o que mudou (pull);
    - depois de cada alteração envia (push): no fim do processamento, depois de
      cada edição no painel, de 30 em 30 segundos com o painel aberto e ao sair.

O resto do sistema usa só conexao() e as funções deste módulo, por isso não
precisa de saber em que modo está.
"""
import atexit
import os
import sqlite3
import threading
import warnings
from contextlib import contextmanager
from datetime import datetime

import pandas as pd

from config import configuracoes as cfg

# o pandas avisa que só "suporta oficialmente" sqlite3/SQLAlchemy — o cliente Turso é compatível
warnings.filterwarnings("ignore", message=".*pandas only supports SQLAlchemy.*")

ESQUEMA = """
-- Etapa 2: Controle de Importação
CREATE TABLE IF NOT EXISTS controle_importacao (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_arquivo     TEXT NOT NULL,
    hash_arquivo     TEXT,
    tamanho_bytes    INTEGER,
    data_recebimento TEXT NOT NULL,
    data_conclusao   TEXT,
    status           TEXT NOT NULL,   -- recebido | processado | duplicado | erro
    linhas_lidas     INTEGER DEFAULT 0,
    linhas_gravadas  INTEGER DEFAULT 0,
    mensagem         TEXT
);
CREATE INDEX IF NOT EXISTS idx_controle_hash ON controle_importacao(hash_arquivo);

-- Áreas do negócio criadas a partir dos ficheiros (nome bonito e quando apareceram)
CREATE TABLE IF NOT EXISTS areas (
    chave      TEXT PRIMARY KEY,   -- ex.: dispositivos_tecnologicos  (tabela dados_<chave>)
    nome       TEXT NOT NULL,      -- ex.: Dispositivos tecnológicos   (o que aparece no painel)
    criada_em  TEXT NOT NULL,
    origem     TEXT                -- de onde veio o nome (ficheiro, coluna categoria, IA…)
);

-- Etapa 9: Histórico completo (auditoria)
CREATE TABLE IF NOT EXISTS historico (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    data_hora      TEXT NOT NULL,
    tipo_evento    TEXT NOT NULL,
    importacao_id  INTEGER,
    nome_arquivo   TEXT,
    detalhe        TEXT
);
"""

PREFIXO_TABELA_DADOS = "dados_"


# ================================================================ modo nuvem (Turso)

def _ler_env() -> None:
    """Lê o ficheiro .env (chave=valor) para as variáveis de ambiente, sem as substituir."""
    ficheiro = cfg.RAIZ / ".env"
    if not ficheiro.exists():
        return
    for linha in ficheiro.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


_ler_env()


class ErroNuvem(Exception):
    """Problema a falar com a base na nuvem (ex.: sem internet na primeira ligação)."""


def _erros_banco() -> tuple:
    erros = [sqlite3.Error, ErroNuvem]
    try:
        import turso
        erros.append(turso.Error)
    except ImportError:
        pass
    return tuple(erros)


ERROS_BANCO = _erros_banco()      # use em "except ERROS_BANCO" (vale para os dois modos)

_nuvem = {"ligacao": None, "por_enviar": False, "ultimo_envio": None, "ultima_rececao": None, "erro": None}
_trinco = threading.RLock()


def nuvem_configurada() -> bool:
    return bool(cfg.NUVEM.get("ativa", True) and os.environ.get("TURSO_DATABASE_URL")
                and os.environ.get("TURSO_AUTH_TOKEN"))


def caminho_replica():
    return cfg.PASTAS["banco"] / "nuvem.db"


def _ligacao_nuvem():
    """Uma só ligação por programa (partilhada pelas threads, protegida pelo trinco)."""
    if _nuvem["ligacao"] is None:
        try:
            import turso.sync
        except ImportError:
            raise ErroNuvem("Falta a biblioteca da nuvem: pip install pyturso")
        replica = caminho_replica()
        replica.parent.mkdir(parents=True, exist_ok=True)
        try:
            _nuvem["ligacao"] = turso.sync.connect(
                str(replica), remote_url=os.environ["TURSO_DATABASE_URL"],
                auth_token=os.environ["TURSO_AUTH_TOKEN"], client_name="sistema-processamento",
                bootstrap_if_empty=not replica.exists())
        except Exception as e:
            raise ErroNuvem(f"Não foi possível ligar à base na nuvem ({e}). "
                            "Confirme a internet e os dados TURSO_… no ficheiro .env.") from e
        atexit.register(enviar_para_nuvem)
        receber_da_nuvem()
    return _nuvem["ligacao"]


def enviar_para_nuvem(forcar: bool = False) -> bool:
    """Envia para a nuvem as alterações feitas neste computador. Sem internet, ficam
    guardadas e são enviadas na próxima vez."""
    if not nuvem_configurada() or _nuvem["ligacao"] is None or not (forcar or _nuvem["por_enviar"]):
        return False
    with _trinco:
        try:
            _nuvem["ligacao"].push()
            _nuvem.update(por_enviar=False, erro=None, ultimo_envio=datetime.now().isoformat(timespec="seconds"))
            return True
        except Exception as e:
            _nuvem["erro"] = f"Sem ligação à nuvem — as alterações ficam guardadas e serão enviadas depois ({e})"
            return False


def receber_da_nuvem() -> bool:
    """Traz o que foi alterado noutros computadores."""
    if not nuvem_configurada() or _nuvem["ligacao"] is None:
        return False
    with _trinco:
        try:
            novidades = _nuvem["ligacao"].pull()
            _nuvem.update(erro=None, ultima_rececao=datetime.now().isoformat(timespec="seconds"))
            return bool(novidades)
        except Exception as e:
            _nuvem["erro"] = f"Sem ligação à nuvem — a trabalhar com a cópia local ({e})"
            return False


def estado_nuvem() -> dict:
    """Para o painel: está na nuvem? Quando foi o último envio? Há algo por enviar?"""
    if not nuvem_configurada():
        return {"modo": "local", "ficheiro": str(cfg.BANCO_DADOS.name)}
    url = os.environ.get("TURSO_DATABASE_URL", "")
    return {"modo": "nuvem", "servico": "Turso", "base": url.split("//")[-1].split(".")[0],
            "por_enviar": _nuvem["por_enviar"], "ultimo_envio": _nuvem["ultimo_envio"],
            "ultima_rececao": _nuvem["ultima_rececao"], "erro": _nuvem["erro"]}


# ================================================================ ligação (os dois modos)

def conectar(somente_leitura: bool = False) -> sqlite3.Connection:
    """Ligação LOCAL (SQLite). No modo nuvem use sempre conexao()."""
    cfg.BANCO_DADOS.parent.mkdir(parents=True, exist_ok=True)
    if somente_leitura:
        # modo "ro" garante que consultas (ex.: geradas pela IA) não alteram nada
        return sqlite3.connect(f"{cfg.BANCO_DADOS.as_uri()}?mode=ro", uri=True)
    return sqlite3.connect(cfg.BANCO_DADOS)


@contextmanager
def conexao(somente_leitura: bool = False):
    """Use sempre:  with conexao() as con: ...   (grava no fim; somente_leitura=True não deixa alterar)."""
    if not nuvem_configurada():
        con = conectar(somente_leitura)
        try:
            yield con
            if not somente_leitura:
                con.commit()
        finally:
            con.close()
        return

    with _trinco:
        con = _ligacao_nuvem()
        if somente_leitura:
            con.execute("PRAGMA query_only = 1")
        try:
            yield con
            if not somente_leitura:
                con.commit()
                _nuvem["por_enviar"] = True
        except BaseException:
            con.rollback()
            raise
        finally:
            if somente_leitura:
                con.execute("PRAGMA query_only = 0")
            con.row_factory = None


def linha_para_dict(cursor, linha) -> dict:
    """row_factory que funciona nos dois modos: cada linha vira {coluna: valor}."""
    return {d[0]: v for d, v in zip(cursor.description, linha)}


def inicializar_banco() -> None:
    with conexao() as con:
        # instrução a instrução e sem comentários (o motor da nuvem não aceita bem
        # comentários com acentos dentro de executescript)
        sem_comentarios = "\n".join(l.split("--")[0] for l in ESQUEMA.splitlines())
        for instrucao in filter(str.strip, sem_comentarios.split(";")):
            con.execute(instrucao)


def tabela_existe(con, tabela: str) -> bool:
    return con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (tabela,)
    ).fetchone() is not None


def tabelas_de_dados(con) -> list[str]:
    linhas = con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE ? ORDER BY name",
        (PREFIXO_TABELA_DADOS + "%",),
    ).fetchall()
    return [l[0] for l in linhas]


def colunas_da_tabela(con, tabela: str) -> list[str]:
    return [r[1] for r in con.execute(f'PRAGMA table_info("{tabela}")')]


def _tipo_sql(serie: pd.Series) -> str:
    if pd.api.types.is_integer_dtype(serie) or pd.api.types.is_bool_dtype(serie):
        return "INTEGER"
    if pd.api.types.is_float_dtype(serie):
        return "REAL"
    return "TEXT"


def inserir_dataframe(con, tabela: str, df: pd.DataFrame) -> int:
    """Insere o DataFrame. Se o arquivo novo trouxer colunas novas,
    elas são acrescentadas à tabela automaticamente."""
    if tabela_existe(con, tabela):
        existentes = set(colunas_da_tabela(con, tabela))
        for coluna in df.columns:
            if coluna not in existentes:
                con.execute(f'ALTER TABLE "{tabela}" ADD COLUMN "{coluna}" {_tipo_sql(df[coluna])}')
    df.to_sql(tabela, con, if_exists="append", index=False)
    return len(df)


def descrever_esquema() -> str:
    """Texto com tabelas e colunas — usado pela IA para gerar consultas SQL."""
    with conexao(somente_leitura=True) as con:
        partes = []
        for tabela in ["controle_importacao", "historico"] + tabelas_de_dados(con):
            if tabela_existe(con, tabela):
                cols = con.execute(f'PRAGMA table_info("{tabela}")').fetchall()
                desc = ", ".join(f"{c[1]} {c[2] or 'TEXT'}" for c in cols)
                partes.append(f"- {tabela}({desc})")
        return "\n".join(partes)


# ================================================================ passar para a nuvem / recomeçar

def _tabelas_do_utilizador(con) -> list[tuple[str, str]]:
    return [(n, sql) for n, sql in con.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL "
        "AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '__turso%' ORDER BY name")]


def migrar_local_para_nuvem(lote: int = 2000) -> dict:
    """Copia a base LOCAL (banco/sistema.db) para a base na NUVEM. As tabelas que já têm
    dados na nuvem não são tocadas (para nunca duplicar). Devolve {tabela: linhas copiadas}."""
    if not nuvem_configurada():
        raise ErroNuvem("A nuvem não está configurada (falta TURSO_DATABASE_URL / TURSO_AUTH_TOKEN no .env).")
    if not cfg.BANCO_DADOS.exists():
        raise ValueError("Não há base local (banco/sistema.db) para enviar.")
    copiadas = {}
    local = sqlite3.connect(f"{cfg.BANCO_DADOS.as_uri()}?mode=ro", uri=True)
    try:
        with conexao() as nuvem:
            for nome, sql in _tabelas_do_utilizador(local):
                nuvem.execute(sql.replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS ", 1)
                              if "IF NOT EXISTS" not in sql.upper() else sql)
                if nuvem.execute(f'SELECT COUNT(*) FROM "{nome}"').fetchone()[0]:
                    copiadas[nome] = "já tinha dados na nuvem — não copiada"
                    continue
                cur = local.execute(f'SELECT rowid, * FROM "{nome}"')
                colunas = ", ".join(["rowid"] + [f'"{d[0]}"' for d in cur.description[1:]])
                marcas = ", ".join("?" * len(cur.description))
                total = 0
                while linhas := cur.fetchmany(lote):
                    nuvem.executemany(f'INSERT INTO "{nome}" ({colunas}) VALUES ({marcas})', linhas)
                    total += len(linhas)
                copiadas[nome] = total
            for (sql,) in local.execute("SELECT sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL"):
                nuvem.execute(sql.replace("CREATE INDEX ", "CREATE INDEX IF NOT EXISTS ", 1)
                              if "IF NOT EXISTS" not in sql.upper() else sql)
    finally:
        local.close()
    enviar_para_nuvem(forcar=True)
    return copiadas


def copia_de_seguranca(destino) -> None:
    """Guarda a base atual (local ou a cópia da nuvem) num ficheiro SQLite."""
    origem = caminho_replica() if nuvem_configurada() else cfg.BANCO_DADOS
    if not origem.exists():
        return
    with _trinco:
        if nuvem_configurada() and _nuvem["ligacao"] is not None:
            _nuvem["ligacao"].commit()
        de, para = sqlite3.connect(origem), sqlite3.connect(destino)
        try:
            de.backup(para)
        finally:
            de.close(); para.close()


def apagar_tudo() -> None:
    """Esvazia a base (usado por 'python main.py recomecar'). Faça antes copia_de_seguranca()."""
    with conexao() as con:
        for nome, _ in _tabelas_do_utilizador(con):
            if nome.startswith(PREFIXO_TABELA_DADOS):
                con.execute(f'DROP TABLE "{nome}"')
            else:
                con.execute(f'DELETE FROM "{nome}"')
    enviar_para_nuvem(forcar=True)
