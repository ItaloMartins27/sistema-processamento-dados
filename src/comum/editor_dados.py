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
        ed.desfazer(57)        # anula a edição nº 57 do histórico

Regras:
  - Só as tabelas de dados (dados_*) podem ser alteradas. O controle de importação
    e o histórico são de auditoria: podem ser consultados, nunca editados.
  - Cada alteração fica registada no histórico (tipo "edicao_manual"), com o
    valor antes e depois e de onde veio (dashboard, linha de comando ou código).
"""
import re
from datetime import datetime

from config import configuracoes as cfg
from src.comum import areas
from src.comum.banco import PREFIXO_TABELA_DADOS, conexao, linha_para_dict, tabelas_de_dados
from src.etapa_09_historico import historico

TABELAS_AUDITORIA = ["areas", "controle_importacao", "historico"]
LIMITE_PADRAO = 2000


# ---------------------------------------------------------------- consulta

def rotulo_tabela(nome: str) -> str:
    if nome == "controle_importacao":
        return "Controle de importação"
    if nome == "historico":
        return "Histórico (auditoria)"
    if nome == "areas":
        return "Áreas criadas"
    return areas.nome_area(nome.removeprefix(PREFIXO_TABELA_DADOS))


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
        con.row_factory = linha_para_dict
        ordem = "DESC" if nome == "historico" else "ASC"
        linhas = [dict(r) for r in con.execute(
            f'SELECT rowid AS _rowid, * FROM "{nome}" ORDER BY rowid {ordem} LIMIT ?', (limite,))]
        con.row_factory = None
        total = con.execute(f'SELECT COUNT(*) FROM "{nome}"').fetchone()[0]
        return {"nome": nome, "rotulo": rotulo_tabela(nome), "editavel": editavel(nome),
                "colunas": _colunas(con, nome), "total": total, "linhas": linhas}


def ler_base(limite: int = LIMITE_PADRAO) -> list[dict]:
    with conexao(somente_leitura=True) as con:
        nomes = _todas_as_tabelas(con)
    return [ler_tabela(n, limite) for n in nomes]


def exportar_csv(nome: str, pesquisa: str = "", so_atencao: bool = False, lote: int = 5000):
    """Tabela COMPLETA em CSV para o Excel (separador ';', decimais com vírgula), aos bocados,
    para funcionar mesmo com milhões de linhas. Usado pelo botão "Descarregar para Excel"."""
    import csv
    import io
    with conexao(somente_leitura=True) as con:
        _validar_tabela(con, nome)
        colunas = [c["nome"] for c in _colunas(con, nome)]
        condicoes, params = [], []
        if so_atencao and "outlier" in colunas:
            condicoes.append('"outlier" = 1')
        if pesquisa.strip():
            condicoes.append("(" + " OR ".join(f'CAST("{c}" AS TEXT) LIKE ?' for c in colunas) + ")")
            params += [f"%{pesquisa.strip()}%"] * len(colunas)
        onde = f" WHERE {' AND '.join(condicoes)}" if condicoes else ""
        cur = con.execute(f'SELECT rowid, * FROM "{nome}"{onde} ORDER BY rowid', params)

        def celula(v):
            if v is None:
                return ""
            return str(v).replace(".", ",") if isinstance(v, float) else v

        buffer = io.StringIO()
        escritor = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
        escritor.writerow(["nº", *colunas])
        yield ("\ufeff" + buffer.getvalue()).encode("utf-8")      # BOM: o Excel reconhece os acentos
        while linhas := cur.fetchmany(lote):
            buffer.seek(0); buffer.truncate()
            escritor.writerows([celula(v) for v in linha] for linha in linhas)
            yield buffer.getvalue().encode("utf-8")


def _ler_linha(con, tabela: str, rowid: int) -> dict | None:
    con.row_factory = linha_para_dict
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


def _preparar(con, tabela: str, valores: dict, exato: bool = False) -> dict:
    """Valida as colunas e converte os valores. exato=True repõe os valores tal e qual (desfazer)."""
    tipos = {c["nome"]: c["tipo"] for c in _colunas(con, tabela)}
    preparado = {}
    for coluna, valor in valores.items():
        if coluna == "_rowid":
            continue
        if coluna not in tipos:
            raise ValueError(f"A coluna '{coluna}' não existe na tabela '{rotulo_tabela(tabela)}'.")
        preparado[coluna] = valor if exato else _converter(valor, tipos[coluna], coluna)
    if not preparado:
        raise ValueError("Nenhuma coluna para alterar.")
    return preparado


# ---------------------------------------------------------------- alteração
# As funções "_..." devolvem também o nº do registo no histórico (usado pelo
# botão "Desfazer" do painel). As públicas devolvem só a linha.

def _registar(detalhe: dict, extra: dict | None) -> int:
    return historico.registrar("edicao_manual", detalhe={**detalhe, **(extra or {})})


def _atualizar(tabela: str, rowid: int, alteracoes: dict, origem: str, extra: dict | None = None,
               exato: bool = False):
    with conexao() as con:
        _validar_tabela(con, tabela, para_editar=True)
        antes = _ler_linha(con, tabela, rowid)
        if not antes:
            raise ValueError(f"O registo nº {rowid} não existe em '{rotulo_tabela(tabela)}'.")
        valores = _preparar(con, tabela, alteracoes, exato=exato)
        sets = ", ".join(f'"{c}" = ?' for c in valores)
        con.execute(f'UPDATE "{tabela}" SET {sets} WHERE rowid = ?', (*valores.values(), rowid))
        depois = _ler_linha(con, tabela, rowid)
    hid = _registar({"acao": "alterar", "tabela": tabela, "registo": rowid, "origem": origem,
                     "antes": {c: antes.get(c) for c in valores}, "depois": valores}, extra)
    return depois, hid


def _inserir(tabela: str, valores: dict, origem: str, extra: dict | None = None,
             automaticos: bool = True, rowid: int | None = None):
    with conexao() as con:
        _validar_tabela(con, tabela, para_editar=True)
        colunas = {c["nome"] for c in _colunas(con, tabela)}
        if automaticos:   # inserção nova: ignora campos vazios e preenche as colunas de controlo
            valores = {k: v for k, v in valores.items() if not (isinstance(v, str) and v.strip() == "")}
            for coluna, valor in {"arquivo_origem": "inserção manual",
                                  "data_importacao": datetime.now().isoformat(timespec="seconds"),
                                  cfg.COLUNA_CATEGORIA: tabela.removeprefix(PREFIXO_TABELA_DADOS),
                                  "outlier": 0}.items():
                if coluna in colunas and coluna not in valores:
                    valores[coluna] = valor
        preparado = _preparar(con, tabela, valores, exato=not automaticos)
        if rowid is not None and _ler_linha(con, tabela, rowid):
            rowid = None                     # o número já foi reutilizado → recebe um novo
        nomes = [f'"{c}"' for c in preparado]
        params = list(preparado.values())
        if rowid is not None:                # repor com o mesmo número que tinha
            nomes.append("rowid"); params.append(rowid)
        cur = con.execute(f'INSERT INTO "{tabela}" ({", ".join(nomes)}) VALUES ({", ".join("?" * len(params))})', params)
        novo = _ler_linha(con, tabela, cur.lastrowid)
    hid = _registar({"acao": "inserir", "tabela": tabela, "registo": novo["_rowid"], "origem": origem,
                     "depois": preparado}, extra)
    return novo, hid


def _apagar(tabela: str, rowid: int, origem: str, extra: dict | None = None):
    with conexao() as con:
        _validar_tabela(con, tabela, para_editar=True)
        antes = _ler_linha(con, tabela, rowid)
        if not antes:
            raise ValueError(f"O registo nº {rowid} não existe em '{rotulo_tabela(tabela)}'.")
        con.execute(f'DELETE FROM "{tabela}" WHERE rowid = ?', (rowid,))
    hid = _registar({"acao": "apagar", "tabela": tabela, "registo": rowid, "origem": origem, "antes": antes}, extra)
    return antes, hid


def atualizar_registo(tabela: str, rowid: int, alteracoes: dict, origem: str = "codigo") -> dict:
    return _atualizar(tabela, rowid, alteracoes, origem)[0]


def inserir_registo(tabela: str, valores: dict, origem: str = "codigo") -> dict:
    return _inserir(tabela, valores, origem)[0]


def apagar_registo(tabela: str, rowid: int, origem: str = "codigo") -> dict:
    return _apagar(tabela, rowid, origem)[0]


# ---------------------------------------------------------------- áreas

def renomear_area(chave: str, nome: str, origem: str = "codigo") -> None:
    """Muda o nome que aparece no painel (a tabela e os dados ficam iguais)."""
    nome = nome.strip()
    if not nome:
        raise ValueError("Escreva o novo nome da área.")
    with conexao() as con:
        if not con.execute(f'SELECT 1 FROM sqlite_master WHERE type="table" AND name=?',
                           (PREFIXO_TABELA_DADOS + chave,)).fetchone():
            raise ValueError(f"A área '{chave}' não existe. Veja as áreas com: python main.py tabelas")
        antes = areas.nome_area(chave)
        con.execute("INSERT INTO areas (chave, nome, criada_em, origem) VALUES (?, ?, ?, 'renomeada') "
                    "ON CONFLICT(chave) DO UPDATE SET nome = excluded.nome",
                    (chave, nome, datetime.now().isoformat(timespec="seconds")))
    historico.registrar("edicao_manual", detalhe={"acao": "renomear_area", "tabela": PREFIXO_TABELA_DADOS + chave,
                                                  "antes": antes, "depois": nome, "origem": origem})


# ---------------------------------------------------------------- desfazer

def _edicoes() -> dict[int, dict]:
    """Todas as edições manuais registadas: {id_no_historico: detalhe}."""
    import json
    with conexao(somente_leitura=True) as con:
        linhas = con.execute("SELECT id, detalhe FROM historico WHERE tipo_evento = 'edicao_manual'").fetchall()
    edicoes = {}
    for hid, detalhe in linhas:
        try:
            edicoes[hid] = json.loads(detalhe)
        except (TypeError, ValueError):
            continue
    return edicoes


def desfazer(historico_id: int, origem: str = "codigo") -> dict:
    """Anula uma edição manual (alterar, inserir ou apagar), usando o que ficou
    guardado no histórico. A anulação também fica registada."""
    edicoes = _edicoes()
    d = edicoes.get(historico_id)
    if d is None:
        raise ValueError(f"Não existe nenhuma edição manual com o nº {historico_id} no histórico.")
    if any(e.get("desfaz") == historico_id for e in edicoes.values()):
        raise ValueError("Esta alteração já foi desfeita.")
    if "desfaz" in d:
        raise ValueError("Isto já é um 'desfazer'. Para repor, edite o registo novamente.")
    acao, tabela, rowid = d.get("acao"), d.get("tabela"), d.get("registo")
    extra = {"desfaz": historico_id}
    if acao == "alterar":
        linha, hid = _atualizar(tabela, rowid, d.get("antes") or {}, origem, extra, exato=True)
    elif acao == "inserir":
        linha, hid = _apagar(tabela, rowid, origem, extra)
    elif acao == "apagar":
        antes = {k: v for k, v in (d.get("antes") or {}).items() if k != "_rowid"}
        linha, hid = _inserir(tabela, antes, origem, extra, automaticos=False, rowid=rowid)
    else:
        raise ValueError("Alterações feitas com SQL não podem ser desfeitas automaticamente.")
    return {"acao": acao, "tabela": tabela, "registo": linha.get("_rowid", rowid), "linha": linha, "historico_id": hid}


_LEITURA = re.compile(r"^\s*(select|with|pragma\s+table_info)\b", re.I)
_AUDITORIA = re.compile(r"\b(controle_importacao|historico|areas)\b", re.I)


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
        raise ValueError("O controle de importação, o histórico e as áreas são de auditoria/controlo e não podem ser alterados com SQL. "
                         "Para mudar o nome de uma área: python main.py renomear-area <chave> \"Novo nome\".")
    with conexao() as con:
        alteradas = con.execute(sql).rowcount
    hid = historico.registrar("edicao_manual", detalhe={"acao": "sql", "sql": sql, "linhas": alteradas, "origem": origem})
    return {"tipo": "alteracao", "linhas_alteradas": alteradas, "historico_id": hid}
