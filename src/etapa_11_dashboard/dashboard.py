"""ETAPA 11 — DASHBOARD (visualização)

Lê o banco SQL e gera um painel HTML em saida/dashboard/index.html.
É um único ficheiro, funciona sem internet e abre em qualquer navegador.

  python main.py dashboard           → gera o painel
  python main.py dashboard --abrir   → gera e abre no navegador
  python main.py painel [--dev]      → abre com servidor local (--dev permite editar a base)

O visual está em template.html (HTML/CSS/JS). Este ficheiro só junta os dados.
Para acrescentar um gráfico: junte a informação em coletar_dados() e
desenhe-a no template (função render... correspondente).
"""
import json
import webbrowser
from datetime import datetime
from pathlib import Path

import pandas as pd

from config import configuracoes as cfg
from src.comum import areas, banco, editor_dados, logger
from src.comum.banco import PREFIXO_TABELA_DADOS, conexao, tabelas_de_dados
from src.etapa_10_ia import cliente_ia

TEMPLATE = Path(__file__).with_name("template.html")
SAIDA = cfg.PASTAS["saida_dashboard"] / "index.html"

# Cores por categoria (claro, escuro) — validadas para daltonismo.
# Construção = laranja/terracota, Vendas = verde-água, Estoque = azul.
CORES_FIXAS = {
    "construcao": ("#eb6834", "#d95926"),
    "vendas": ("#1baf7a", "#199e70"),
    "estoque": ("#2a78d6", "#3987e5"),
    cfg.CATEGORIA_PADRAO: ("#898781", "#898781"),
}
# Categorias novas recebem a próxima cor livre, sempre pela mesma ordem.
CORES_EXTRA = [("#eda100", "#c98500"), ("#e87ba4", "#d55181"), ("#008300", "#0ca30c"),
               ("#6250d6", "#9085e9"), ("#e34948", "#e66767")]

COLUNAS_TECNICAS = {"importacao_id", "data_importacao", "outlier_colunas", cfg.COLUNA_CATEGORIA, "hash_linha"}
MAX_LINHAS_TABELA = 300


def _cores() -> dict:
    """Cada área tem sempre a mesma cor: as conhecidas têm cor fixa, as criadas pelos
    ficheiros recebem a próxima cor livre pela ordem em que apareceram."""
    cores = dict(CORES_FIXAS)
    livres = iter(CORES_EXTRA)
    for chave in areas.listar():
        if chave not in cores:
            cores[chave] = next(livres, ("#898781", "#898781"))
    return cores


def _registos(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", force_ascii=False, date_format="iso"))


def _coluna_data(df):
    for c in df.columns:
        if c != "data_importacao" and any(p in c for p in cfg.PALAVRAS_COLUNA_DATA):
            if df[c].notna().any():
                return c
    return None


def _colunas_numericas(df):
    resultado = []
    for c in df.columns:
        if c in COLUNAS_TECNICAS or c == "outlier" or c.startswith(("id", "codigo", "cod_")):
            continue
        serie = pd.to_numeric(df[c], errors="coerce")
        if df[c].notna().any() and serie.notna().sum() >= 0.8 * df[c].notna().sum():
            resultado.append(c)
    return resultado


def _info_categoria(chave: str, df: pd.DataFrame, cor) -> dict:
    nome = areas.nome_area(chave)
    numericas = _colunas_numericas(df)
    metricas = []
    for c in numericas[:3]:
        serie = pd.to_numeric(df[c], errors="coerce")
        metricas.append({"coluna": c, "soma": float(serie.sum()), "media": float(serie.mean())})

    # Série temporal: soma de uma coluna "valor" (ou contagem) por data
    serie_tempo, col_data, col_valor = [], _coluna_data(df), None
    if col_data:
        com_data = df[df[col_data].notna()]
        # só serve uma coluna numérica que tenha valores nas linhas que têm data
        candidatas = [c for c in numericas
                      if pd.to_numeric(com_data[c], errors="coerce").notna().mean() >= 0.5]
        col_valor = next((c for c in candidatas if "valor" in c), candidatas[0] if candidatas else None)
        base = df[[col_data]].copy()
        base["v"] = pd.to_numeric(df[col_valor], errors="coerce") if col_valor else 1
        agrupado = base.dropna(subset=[col_data]).groupby(col_data)["v"].sum().sort_index()
        serie_tempo = [{"data": str(k), "valor": float(v)} for k, v in agrupado.items()]

    visiveis = [c for c in df.columns if c not in COLUNAS_TECNICAS]
    return {
        "chave": chave, "nome": nome, "cor": {"claro": cor[0], "escuro": cor[1]},
        "total": int(len(df)),
        "outliers": int(pd.to_numeric(df.get("outlier", 0), errors="coerce").fillna(0).sum()) if "outlier" in df else 0,
        "arquivos": int(df["arquivo_origem"].nunique()) if "arquivo_origem" in df else 0,
        "metricas": metricas,
        "serie": serie_tempo, "serie_data": col_data, "serie_valor": col_valor,
        "colunas": visiveis,
        "linhas": _registos(df[visiveis].head(MAX_LINHAS_TABELA)),
    }


def _texto_ia(caminho: Path) -> str:
    """Devolve só a parte do resumo escrita pela IA (vazio se não houver)."""
    texto = caminho.read_text(encoding="utf-8")
    marcador = "== RESUMO ESCRITO PELA IA"
    if marcador not in texto:
        return ""
    return texto.split(marcador, 1)[1].split("==\n", 1)[-1].strip()


def coletar_dados() -> dict:
    cores = _cores()
    with conexao(somente_leitura=True) as con:
        importacoes = pd.read_sql("SELECT * FROM controle_importacao ORDER BY id DESC", con)
        historico = pd.read_sql("SELECT * FROM historico ORDER BY id DESC LIMIT 60", con)
        tabelas = {t.removeprefix(PREFIXO_TABELA_DADOS): pd.read_sql(f'SELECT * FROM "{t}"', con)
                   for t in tabelas_de_dados(con)}

    # ordem fixa: categorias da configuração primeiro, "outros" no fim
    conhecidas = list(areas.listar())
    ordem = [c for c in conhecidas if c in tabelas] + \
            [c for c in tabelas if c not in conhecidas and c != cfg.CATEGORIA_PADRAO] + \
            ([cfg.CATEGORIA_PADRAO] if cfg.CATEGORIA_PADRAO in tabelas else [])
    categorias = [_info_categoria(c, tabelas[c], cores.get(c, cores[cfg.CATEGORIA_PADRAO])) for c in ordem]

    status = importacoes["status"].value_counts().to_dict() if not importacoes.empty else {}
    pastas_txt = [p for p in cfg.PASTAS["saida_txt"].glob("*") if p.is_dir()]
    resumos = sorted(cfg.PASTAS["saida_resumos"].glob("resumo_*.txt"))
    ia_ok, ia_motivo = cliente_ia.ia_disponivel()

    lidas = int(importacoes["linhas_lidas"].fillna(0).sum()) if not importacoes.empty else 0
    gravadas = sum(c["total"] for c in categorias)
    return {
        "gerado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "kpis": {
            "recebidos": int(len(importacoes)),
            "processados": int(status.get("processado", 0)),
            "duplicados": int(status.get("duplicado", 0)),
            "erros": int(status.get("erro", 0)),
            "linhas_lidas": lidas,
            "registos": gravadas,
            "outliers": sum(c["outliers"] for c in categorias),
            "categorias": len(categorias),
            "exportacoes": len(pastas_txt),
            "resumos": len(resumos),
        },
        "ia": {"disponivel": ia_ok, "motivo": ia_motivo, "modelo": cfg.IA["modelo"]},
        "etapas_ativas": cfg.ETAPAS_ATIVAS,
        "categorias": categorias,
        "importacoes": _registos(importacoes.head(50)),
        "historico": _registos(historico),
        "resumo": resumos[-1].read_text(encoding="utf-8") if resumos else "",
        "resumo_ia": _texto_ia(resumos[-1]) if resumos else "",
        "titulo": cfg.DASHBOARD.get("titulo", "Painel de Gestão"),
        "empresa": cfg.DASHBOARD.get("empresa", ""),
    }


def gerar_html(modo: str = "leitura", token: str | None = None, api: bool = False) -> str:
    """HTML do painel. modo 'leitura' = cliente (só ver); 'dev' = pode editar
    (só funciona através do servidor local: python main.py painel --dev)."""
    dados = coletar_dados()
    dados["base"] = editor_dados.ler_base()
    dados["modo"] = modo if api else "leitura"
    dados["api"] = api
    dados["token"] = token if api else None
    dados["pode_importar"] = bool(api and token and (modo == "dev" or cfg.DASHBOARD.get("importar_no_modo_consulta", True)))
    dados["extensoes"] = cfg.EXTENSOES_ACEITAS
    dados["nuvem"] = banco.estado_nuvem()
    json_dados = json.dumps(dados, ensure_ascii=False, default=str).replace("</", "<\\/")
    return TEMPLATE.read_text(encoding="utf-8").replace("/*__DADOS__*/null", json_dados)


def gerar(abrir: bool = False) -> Path:
    """Ficheiro estático (o que se envia ao cliente): sempre só de consulta."""
    html = gerar_html(modo="leitura", api=False)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(html, encoding="utf-8")
    logger.info(f"Dashboard gerado: {SAIDA.relative_to(cfg.RAIZ)}")
    if abrir:
        webbrowser.open(SAIDA.as_uri())
    return SAIDA
