"""
EDITOR DA BASE DE DADOS — ler e alterar registos por código

Usado em três sítios (todos passam por aqui, por isso as regras são as mesmas):
  1. Dashboard em modo desenvolvedor  (python main.py painel --dev)
  2. Linha de comando                 (python main.py editar / inserir / apagar / executar)
  3. O seu próprio código Python:

        from src.comum import editor_dados as ed
        ed.listar_tabelas()
        ed.ler_tabela("dados_vendas")
        ed.atualizar_registo("dados_vendas", 3, {"cliente": "Ana Silva"})
        ed.inserir_registo("dados_estoque", {"descricao": "Cimento", "stock_atual": 40})
        ed.apagar_registo("dados_outros", 2)
        ed.executar_sql("UPDATE dados_vendas SET valor_total = 0 WHERE id_venda = 9")

Regras:
  - Só as tabelas de dados (dados_*) podem ser alteradas. O controle de importação
    e o histórico são de auditoria: podem ser consultados, nunca editados.
  - Cada alteração fica registada no histórico (tipo "edicao_manual"), com o
    valor antes e depois e de onde veio (dashboard, linha de comando ou código).
"""
import re
import sqlite3
from datetime import datetime

from config import configuracoes as cfg
from src.comum.banco import PREFIXO_TABELA_DADOS, conexao, tabelas_de_dados
from src.etapa_09_historico import historico

TABELAS_AUDITORIA = ["controle_importacao", "historico"]
LIMITE_PADRAO = 2000


# ---------------------------------------------------------------- consulta

def rotulo_tabela(nome: str) -> str:
    if nome == "controle_importacao":
        return "Controle de importação"
    if nome == "historico":
        return "Histórico (auditoria)"
    chave = nome.removeprefix(PREFIXO_TABELA_DADOS)
    return cfg.CATEGORIAS.get(chave, {}).get("nome", chave.capitalize())


def _todas_as_tabelas(con) -> list[str]:
    existentes = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return tabelas_de_dados(con) + [t for t in TABELAS_AUDITORIA if t in existentes]


def editavel(nome: str) -> bool:
    return nome.startswith(PREFIXO_TABELA_DADOS)


def _validar_tabela(con, nome: str, para_editar: bool = False) -> None:
    if nome not in _todas_as_tabelas(con):
        raise ValueError(f"A tabela '{nome}' não existe.")
    if para_editar and not editavel(nome):
        raise ValueError(f"A tabela '{rotulo_tabela(nome)}' é de auditoria e não pode ser alterada.")


def _colunas(con, tabela: str) -> list[dict]:
    return [{"nome": r[1], "tipo": (r[2] or "TEXT").upper()}
            for r in con.execute(f'PRAGMA table_info("{tabela}")')]


def listar_tabelas() -> list[dict]:
    with conexao(somente_leitura=True) as con:
        return [{"nome": t, "rotulo": rotulo_tabela(t), "editavel": editavel(t),
                 "total": con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]}
                for t in _todas_as_tabelas(con)]


def ler_tabela(nome: str, limite: int = LIMITE_PADRAO) -> dict:
    """Colunas, tipos e linhas (cada linha traz o seu número interno '_rowid')."""
    with conexao(somente_leitura=True) as con:
        _validar_tabela(con, nome)
        con.row_factory = sqlite3.Row
        ordem = "DESC" if nome == "historico" else "ASC"
        linhas = [dict(r) for r in con.execute(
            f'SELECT rowid AS _rowid, * FROM "{nome}" ORDER BY rowid {ordem} LIMIT ?', (limite,))]
        total = con.execute(f'SELECT COUNT(*) FROM "{nome}"').fetchone()[0]
        return {"nome": nome, "rotulo": rotulo_tabela(nome), "editavel": editavel(nome),
                "colunas": _colunas(con, nome), "total": total, "linhas": linhas}


def ler_base(limite: int = LIMITE_PADRAO) -> list[dict]:
    with conexao(somente_leitura=True) as con:
        nomes = _todas_as_tabelas(con)
    return [ler_tabela(n, limite) for n in nomes]


def _ler_linha(con, tabela: str, rowid: int) -> dict | None:
    con.row_factory = sqlite3.Row
    linha = con.execute(f'SELECT rowid AS _rowid, * FROM "{tabela}" WHERE rowid = ?', (rowid,)).fetchone()
    con.row_factory = None
    return dict(linha) if linha else None


# ---------------------------------------------------------------- conversão

def _converter(valor, tipo: str, coluna: str):
    """Converte o texto escrito pelo utilizador para o tipo da coluna."""
    if valor is None or (isinstance(valor, str) and valor.strip() == ""):
        return None
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return valor
    texto = str(valor).strip()
    if tipo in ("INTEGER", "REAL"):
        numero = texto.replace("€", "").replace(" ", "")
        if "," in numero:                       # 1.234,50 → 1234.50
            numero = numero.replace(".", "").replace(",", ".")
        try:
            convertido = float(numero)
        except ValueError:
            raise ValueError(f"A coluna '{coluna}' só aceita números (recebido: '{texto}').")
        return int(convertido) if tipo == "INTEGER" and convertido.is_integer() else convertido
    return texto


def _preparar(con, tabela: str, valores: dict) -> dict:
    tipos = {c["nome"]: c["tipo"] for c in _colunas(con, tabela)}
    preparado = {}
    for coluna, valor in valores.items():
        if coluna == "_rowid":
            continue
        if coluna not in tipos:
            raise ValueError(f"A coluna '{coluna}' não existe na tabela '{rotulo_tabela(tabela)}'.")
        preparado[coluna] = _converter(valor, tipos[coluna], coluna)
    if not preparado:
        raise ValueError("Nenhuma coluna para alterar.")
    return preparado


# ---------------------------------------------------------------- alteração

def atualizar_registo(tabela: str, rowid: int, alteracoes: dict, origem: str = "codigo") -> dict:
    with conexao() as con:
        _validar_tabela(con, tabela, para_editar=True)
        antes = _ler_linha(con, tabela, rowid)
        if not antes:
            raise ValueError(f"O registo nº {rowid} não existe em '{rotulo_tabela(tabela)}'.")
        valores = _preparar(con, tabela, alteracoes)
        sets = ", ".join(f'"{c}" = ?' for c in valores)
        con.execute(f'UPDATE "{tabela}" SET {sets} WHERE rowid = ?', (*valores.values(), rowid))
        depois = _ler_linha(con, tabela, rowid)
    historico.registrar("edicao_manual", detalhe={
        "acao": "alterar", "tabela": tabela, "registo": rowid, "origem": origem,
        "antes": {c: antes.get(c) for c in valores}, "depois": valores})
    return depois


def inserir_registo(tabela: str, valores: dict, origem: str = "codigo") -> dict:
    with conexao() as con:
        _validar_tabela(con, tabela, para_editar=True)
        colunas = {c["nome"] for c in _colunas(con, tabela)}
        valores = {k: v for k, v in valores.items() if not (isinstance(v, str) and v.strip() == "")}
        # preenchimento automático das colunas de controlo
        automaticos = {"arquivo_origem": "inserção manual",
                       "data_importacao": datetime.now().isoformat(timespec="seconds"),
                       cfg.COLUNA_CATEGORIA: tabela.removeprefix(PREFIXO_TABELA_DADOS),
                       "outlier": 0}
        for coluna, valor in automaticos.items():
            if coluna in colunas and coluna not in valores:
                valores[coluna] = valor
        preparado = _preparar(con, tabela, valores)
        nomes = ", ".join(f'"{c}"' for c in preparado)
        cur = con.execute(f'INSERT INTO "{tabela}" ({nomes}) VALUES ({", ".join("?" * len(preparado))})',
                          tuple(preparado.values()))
        novo = _ler_linha(con, tabela, cur.lastrowid)
    historico.registrar("edicao_manual", detalhe={
        "acao": "inserir", "tabela": tabela, "registo": novo["_rowid"], "origem": origem, "depois": preparado})
    return novo


def apagar_registo(tabela: str, rowid: int, origem: str = "codigo") -> dict:
    with conexao() as con:
        _validar_tabela(con, tabela, para_editar=True)
        antes = _ler_linha(con, tabela, rowid)
        if not antes:
            raise ValueError(f"O registo nº {rowid} não existe em '{rotulo_tabela(tabela)}'.")
        con.execute(f'DELETE FROM "{tabela}" WHERE rowid = ?', (rowid,))
    historico.registrar("edicao_manual", detalhe={
        "acao": "apagar", "tabela": tabela, "registo": rowid, "origem": origem, "antes": antes})
    return antes


_LEITURA = re.compile(r"^\s*(select|with|pragma\s+table_info)\b", re.I)
_AUDITORIA = re.compile(r"\b(controle_importacao|historico)\b", re.I)


def executar_sql(sql: str, origem: str = "codigo", limite: int = 500) -> dict:
    """Executa UMA instrução SQL. Leituras devolvem linhas; alterações devolvem
    quantas linhas mudaram. Não deixa alterar as tabelas de auditoria."""
    sql = sql.strip().rstrip(";").strip()
    if not sql:
        raise ValueError("Escreva uma instrução SQL.")
    if ";" in sql:
        raise ValueError("Execute uma instrução de cada vez (sem ';' no meio).")
    if _LEITURA.match(sql):
        with conexao(somente_leitura=True) as con:
            cur = con.execute(sql)
            colunas = [d[0] for d in cur.description or []]
            linhas = [dict(zip(colunas, r)) for r in cur.fetchmany(limite)]
        return {"tipo": "leitura", "colunas": colunas, "linhas": linhas}
    if _AUDITORIA.search(sql):
        raise ValueError("O controle de importação e o histórico são de auditoria e não podem ser alterados.")
    with conexao() as con:
        alteradas = con.execute(sql).rowcount
    historico.registrar("edicao_manual", detalhe={"acao": "sql", "sql": sql, "linhas": alteradas, "origem": origem})
    return {"tipo": "alteracao", "linhas_alteradas": alteradas}
