"""
ÁREAS DO NEGÓCIO — criadas a partir dos próprios ficheiros

As áreas NÃO são fixas. Quando chega um ficheiro de um assunto novo, a área
é criada com um nome tirado do ficheiro:

    dispositivos_tecnologicos_jan2026.xlsx  →  área "Dispositivos tecnológicos"
    teclados e ratos - novembro.csv         →  área "Teclados e ratos"
    vendas_novembro.csv                     →  área "Vendas" (já existe → reutiliza)

As áreas de config/configuracoes.py (CATEGORIAS) são só "áreas conhecidas com
palavras-chave": ajudam quando o nome do ficheiro não diz nada. Pode deixá-las
vazias (CATEGORIAS = {}) e o sistema cria todas as áreas sozinho.

Cada área criada fica guardada na tabela `areas` do banco (chave, nome bonito,
quando e como foi criada), para manter o mesmo nome e a mesma cor para sempre.
"""
import re
from datetime import datetime

from config import configuracoes as cfg
from src.comum.banco import conexao
from src.comum.texto import normalizar

# Palavras que não dizem nada sobre o ASSUNTO do ficheiro (são ignoradas no nome)
PALAVRAS_VAZIAS = {
    "relatorio", "relatorios", "report", "reports", "export", "exportacao", "extracao", "extract",
    "dados", "data", "ficheiro", "ficheiros", "arquivo", "arquivos", "file", "files", "final",
    "copia", "copy", "novo", "nova", "novos", "lista", "listagem", "tabela", "planilha", "folha",
    "sheet", "base", "mensal", "semanal", "diario", "anual", "trimestral", "total", "geral",
    "versao", "rev", "v", "de", "do", "da", "dos", "das", "em", "para", "por", "the", "of", "and",
    "a", "o", "os", "as", "q1", "q2", "q3", "q4", "t1", "t2", "t3", "t4", "s1", "s2", "ok", "atualizado",
    "registos", "registo", "registros", "diversos", "varios", "outros", "misc", "importacao", "upload",
}
MESES = {
    "janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro",
    "outubro", "novembro", "dezembro", "jan", "fev", "abr", "mai", "jun", "jul", "ago", "set",
    "out", "nov", "dez", "january", "february", "march", "april", "may", "june", "july",
    "august", "september", "october", "november", "december", "feb", "apr", "aug", "sep", "oct", "dec",
}
# Repor acentos em palavras comuns (os nomes de ficheiros costumam vir sem acentos)
ACENTOS = {
    "tecnologicos": "tecnológicos", "tecnologicas": "tecnológicas", "tecnologico": "tecnológico",
    "tecnologia": "tecnologia", "informatica": "informática", "informaticos": "informáticos",
    "eletronicos": "eletrónicos", "electronicos": "eletrónicos", "eletronica": "eletrónica",
    "perifericos": "periféricos", "acessorios": "acessórios", "telemoveis": "telemóveis",
    "maquinas": "máquinas", "veiculos": "veículos", "pecas": "peças", "servicos": "serviços",
    "logistica": "logística", "construcao": "construção", "inventario": "inventário",
    "armazem": "armazém", "financas": "finanças", "credito": "crédito", "debito": "débito",
    "faturacao": "faturação", "producao": "produção", "manutencao": "manutenção",
    "comunicacao": "comunicação", "formacao": "formação", "saude": "saúde", "seguranca": "segurança",
    "escritorio": "escritório", "informacao": "informação", "operacoes": "operações",
    "aquisicoes": "aquisições", "devolucoes": "devoluções", "reparacoes": "reparações",
    "comissoes": "comissões", "salarios": "salários", "funcionarios": "funcionários",
    "orcamento": "orçamento", "promocoes": "promoções", "eletrodomesticos": "eletrodomésticos",
    "armazens": "armazéns", "camioes": "camiões", "energia": "energia", "agua": "água",
}
MAX_CARACTERES_CHAVE = 40


def chave_de(nome: str) -> str:
    """'Dispositivos tecnológicos' → 'dispositivos_tecnologicos' (usado no nome da tabela)."""
    chave = re.sub(r"[^a-z0-9]+", "_", normalizar(nome)).strip("_")
    return chave[:MAX_CARACTERES_CHAVE].strip("_") or cfg.CATEGORIA_PADRAO


def _palavras_do_nome(nome_ficheiro: str) -> list[str]:
    base = re.sub(r"\.[A-Za-z0-9]{2,5}$", "", nome_ficheiro)            # tira a extensão
    base = re.sub(r"([a-z])([A-Z])", r"\1 \2", base)                     # camelCase → camel Case
    palavras = re.split(r"[^a-z0-9]+", normalizar(base))
    uteis = []
    for p in palavras:
        p = re.sub(r"\d+$", "", p) if not p.isdigit() else ""            # "jan2026" → "jan"
        if p == "e":                                                      # "teclados e ratos"
            if uteis and uteis[-1] != "e":
                uteis.append(p)
            continue
        if len(p) < 2 or p in PALAVRAS_VAZIAS or p in MESES:
            continue
        uteis.append(p)
    while uteis and uteis[-1] == "e":
        uteis.pop()
    return uteis


def nome_bonito(palavras: list[str]) -> str:
    texto = " ".join(ACENTOS.get(p, p) for p in palavras)
    return texto[:1].upper() + texto[1:]


# ---------------------------------------------------------------- banco

def listar() -> dict[str, str]:
    """Todas as áreas conhecidas {chave: nome}: as da configuração e as criadas pelos ficheiros."""
    areas = {chave: dados["nome"] for chave, dados in cfg.CATEGORIAS.items()}
    try:
        with conexao(somente_leitura=True) as con:
            for chave, nome in con.execute("SELECT chave, nome FROM areas ORDER BY criada_em, chave"):
                areas.setdefault(chave, nome)
    except Exception:            # banco ainda não existe
        pass
    return areas


def nome_area(chave: str) -> str:
    if chave == cfg.CATEGORIA_PADRAO:
        return "Outros"
    return listar().get(chave) or nome_bonito(chave.split("_"))


def registar(chave: str, nome: str, origem: str) -> None:
    """Guarda uma área nova (se já existir, não muda nada)."""
    if chave in cfg.CATEGORIAS or chave == cfg.CATEGORIA_PADRAO:
        return
    with conexao() as con:
        con.execute("INSERT OR IGNORE INTO areas (chave, nome, criada_em, origem) VALUES (?, ?, ?, ?)",
                    (chave, nome, datetime.now().isoformat(timespec="seconds"), origem))


# ---------------------------------------------------------------- decidir pelo nome do ficheiro

def area_do_nome(nome_ficheiro: str) -> tuple[str, str] | None:
    """Área sugerida pelo NOME do ficheiro → (chave, nome) ou None se o nome não diz nada.

    Se já existir uma área parecida (mesmas palavras, ou umas contidas nas outras),
    reutiliza-a: "dispositivos_jan.xlsx" e "dispositivos_fev.xlsx" vão para a mesma área.
    """
    palavras = _palavras_do_nome(nome_ficheiro)
    if not palavras:
        return None
    novas = set(palavras)
    for chave, nome in listar().items():
        existentes = set(chave.split("_"))
        if novas <= existentes or existentes <= novas:
            return chave, nome
    nome = nome_bonito(palavras)
    return chave_de(nome), nome


def area_de_texto(texto: str) -> tuple[str, str] | None:
    """Área a partir de um texto livre (ex.: valor da coluna 'categoria' ou sugestão da IA)."""
    texto = str(texto).strip()
    if not texto:
        return None
    for chave, nome in listar().items():
        if normalizar(texto) in (normalizar(nome), chave.replace("_", " "), chave):
            return chave, nome
    nome = texto[:1].upper() + texto[1:]
    return chave_de(nome), nome
