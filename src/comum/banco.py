"""
Ligação ao banco de dados SQL (SQLite — um ficheiro, sem servidor).

Para trocar por outro banco (PostgreSQL, SQL Server, MySQL) basta alterar
a função conectar() — o resto do sistema usa só as funções deste módulo.
"""
import sqlite3
from contextlib import contextmanager

import pandas as pd

from config import configuracoes as cfg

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


def conectar(somente_leitura: bool = False) -> sqlite3.Connection:
    cfg.BANCO_DADOS.parent.mkdir(parents=True, exist_ok=True)
    if somente_leitura:
        # modo "ro" garante que consultas (ex.: geradas pela IA) não alteram nada
        return sqlite3.connect(f"{cfg.BANCO_DADOS.as_uri()}?mode=ro", uri=True)
    return sqlite3.connect(cfg.BANCO_DADOS)


@contextmanager
def conexao(somente_leitura: bool = False):
    con = conectar(somente_leitura)
    try:
        yield con
        if not somente_leitura:
            con.commit()
    finally:
        con.close()


def inicializar_banco() -> None:
    with conexao() as con:
        con.executescript(ESQUEMA)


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
