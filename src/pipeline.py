"""
=====================================================================
 ORQUESTRADOR — liga todas as etapas do fluxograma, pela ordem
=====================================================================

  NOVOS ARQUIVOS → [1] Pasta de Entrada
                 → [2] Controle de Importação (Banco de Dados)
                 → [3] Verificação de Duplicidade (Hash)
                        ├─ já existe → não processar → registar no histórico
                        └─ novo      → [4] Python/Power Query (leitura)
                                     → [5] Tratamento e Limpeza
                                     → [6] Classificação (Construção/Vendas/Estoque)
                                     → [7] Armazenamento em SQL
  Dados Tratados → [8] Exportação TXT (analistas)
                 → [9] Histórico completo (auditoria)
                 → [10] Inteligência Artificial (resumos, consultas, classificação)
                 → [11] Dashboard (painel visual em saida/dashboard/index.html)

COMO MUDAR:
 - Ligar/desligar uma etapa → config/configuracoes.py (ETAPAS_ATIVAS)
 - Retirar uma etapa de vez → apague a linha dela em ETAPAS_POR_ARQUIVO
                               ou ETAPAS_FINAIS (mais abaixo)
 - Acrescentar uma etapa    → crie a pasta src/etapa_XX_nome/, escreva uma
                               função que recebe `ctx` e registe-a na lista
"""
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from config import configuracoes as cfg
from src.comum import logger
from src.comum import banco
from src.comum.banco import inicializar_banco
from src.etapa_01_entrada import entrada
from src.etapa_02_controle_importacao import controle
from src.etapa_03_duplicidade import duplicidade
from src.etapa_04_leitura import leitor
from src.etapa_05_limpeza import limpeza
from src.etapa_06_classificacao import classificador
from src.etapa_07_armazenamento import armazenamento
from src.etapa_08_exportacao import exportar_txt
from src.etapa_09_historico import historico
from src.etapa_10_ia import classificacao_ia, resumos
from src.etapa_11_dashboard import dashboard


@dataclass
class ContextoArquivo:
    """Tudo o que se sabe sobre UM arquivo enquanto passa pelas etapas."""
    arquivo: Path
    importacao_id: int | None = None
    hash_arquivo: str | None = None
    df: pd.DataFrame | None = None
    dados_por_categoria: dict = field(default_factory=dict)
    linhas_lidas: int = 0
    linhas_gravadas: int = 0
    linhas_repetidas: int = 0     # linhas que já existiam (vindas de outros ficheiros)
    parar: bool = False           # uma etapa pode mandar parar (ex.: duplicado)
    status: str = "recebido"
    mensagem: str = ""


@dataclass
class ContextoExecucao:
    """Junta os resultados de todos os arquivos desta execução."""
    arquivos: list = field(default_factory=list)

    @property
    def processados(self):
        return [a for a in self.arquivos if a.status == "processado"]

    def dados_tratados(self) -> dict[str, pd.DataFrame]:
        juntos: dict[str, list] = {}
        for a in self.processados:
            for cat, df in a.dados_por_categoria.items():
                juntos.setdefault(cat, []).append(df.assign(arquivo_origem=a.arquivo.name))
        return {cat: pd.concat(lista, ignore_index=True) for cat, lista in juntos.items()}


# ===================== ETAPAS POR ARQUIVO (2 → 7) =====================

def etapa_controle_importacao(ctx: ContextoArquivo):
    logger.titulo_etapa(2, "Controle de Importação (Banco de Dados)")
    ctx.importacao_id = controle.registrar_recebimento(ctx.arquivo)
    historico.registrar("recebido", ctx.arquivo.name, ctx.importacao_id)


def etapa_duplicidade(ctx: ContextoArquivo):
    logger.titulo_etapa(3, "Verificação de Duplicidade (Hash do Arquivo)")
    if not cfg.ETAPAS_ATIVAS["verificar_duplicidade"]:
        logger.info("Etapa desligada na configuração")
        return
    duplicado, ctx.hash_arquivo, anterior = duplicidade.verificar(ctx.arquivo, ctx.importacao_id)
    if duplicado:
        ctx.parar, ctx.status = True, "duplicado"
        ctx.mensagem = f"igual à importação nº {anterior['id']} ({anterior['nome_arquivo']})"
        controle.atualizar(ctx.importacao_id, status="duplicado", mensagem=ctx.mensagem)
        historico.registrar("duplicado_nao_processado", ctx.arquivo.name, ctx.importacao_id,
                            {"hash": ctx.hash_arquivo, "importacao_original": anterior["id"]})
        logger.info("Registado no histórico como DUPLICADO")


def etapa_leitura(ctx: ContextoArquivo):
    logger.titulo_etapa(4, "Power Query / Python — leitura do arquivo")
    ctx.df = leitor.ler_arquivo(ctx.arquivo)
    ctx.linhas_lidas = len(ctx.df)


def etapa_limpeza(ctx: ContextoArquivo):
    logger.titulo_etapa(5, "Tratamento e Limpeza dos Dados")
    if not cfg.ETAPAS_ATIVAS["limpeza"]:
        logger.info("Etapa desligada na configuração")
        return
    ctx.df, relatorio = limpeza.limpar(ctx.df)
    historico.registrar("limpeza", ctx.arquivo.name, ctx.importacao_id, relatorio)


def etapa_classificacao(ctx: ContextoArquivo):
    logger.titulo_etapa(6, "Classificação por Categoria")
    if not cfg.ETAPAS_ATIVAS["classificacao"]:
        logger.info(f"Etapa desligada → tudo vai para '{cfg.CATEGORIA_PADRAO}'")
        ctx.dados_por_categoria = {cfg.CATEGORIA_PADRAO: ctx.df}
        return
    ctx.dados_por_categoria = classificador.classificar(ctx.df, ctx.arquivo.name)
    historico.registrar("classificacao", ctx.arquivo.name, ctx.importacao_id,
                        {c: len(d) for c, d in ctx.dados_por_categoria.items()})


def etapa_armazenamento(ctx: ContextoArquivo):
    logger.titulo_etapa(7, "Armazenamento em SQL")
    if not cfg.ETAPAS_ATIVAS["armazenamento_sql"]:
        logger.info("Etapa desligada na configuração")
        return
    ctx.linhas_gravadas, ctx.linhas_repetidas = armazenamento.salvar(
        ctx.dados_por_categoria, ctx.importacao_id, ctx.arquivo.name)


# Para retirar/acrescentar etapas por arquivo, edite esta lista:
ETAPAS_POR_ARQUIVO = [
    etapa_controle_importacao,
    etapa_duplicidade,
    etapa_leitura,
    etapa_limpeza,
    etapa_classificacao,
    etapa_armazenamento,
]


# ===================== ETAPAS FINAIS (8 → 10) =====================

def etapa_exportacao(execucao: ContextoExecucao):
    logger.titulo_etapa(8, "Dados Tratados → Exportação TXT (uso pelos analistas)")
    if not cfg.ETAPAS_ATIVAS["exportacao_txt"]:
        logger.info("Etapa desligada na configuração")
        return
    arquivos = exportar_txt.exportar(execucao.dados_tratados())
    historico.registrar("exportacao_txt", detalhe=[str(a.relative_to(cfg.RAIZ)) for a in arquivos])


def etapa_historico(execucao: ContextoExecucao):
    logger.titulo_etapa(9, "Histórico Completo (consultas futuras e auditoria)")
    if not cfg.ETAPAS_ATIVAS["historico"]:
        logger.info("Etapa desligada na configuração")
        return
    tabela = historico.resumo_execucao([{
        "arquivo": a.arquivo.name, "status": a.status, "linhas_lidas": a.linhas_lidas,
        "linhas_gravadas": a.linhas_gravadas, "linhas_repetidas": a.linhas_repetidas, "mensagem": a.mensagem,
    } for a in execucao.arquivos])
    logger.info("Resumo desta execução:\n" + tabela.to_string(index=False))
    logger.info("Consultar mais tarde: python main.py historico | python main.py importacoes")


def etapa_ia(execucao: ContextoExecucao):
    logger.titulo_etapa(10, "Integração com Inteligência Artificial")
    if not cfg.ETAPAS_ATIVAS["integracao_ia"]:
        logger.info("Etapa desligada na configuração")
        return
    logger.info("[10c] Classificação automática das linhas em 'outros'")
    classificacao_ia.reclassificar_outros([a.importacao_id for a in execucao.processados])
    logger.info("[10a] Resumos automáticos")
    resumos.gerar_resumos()
    logger.info('[10b] Consultas em texto natural: python main.py perguntar "a sua pergunta"')


def etapa_dashboard(execucao: ContextoExecucao):
    logger.titulo_etapa(11, "Dashboard — painel visual")
    if not cfg.ETAPAS_ATIVAS.get("dashboard", True):
        logger.info("Etapa desligada na configuração")
        return
    dashboard.gerar()
    logger.info("Abrir no navegador: python main.py dashboard --abrir")


# Para retirar/acrescentar etapas finais, edite esta lista:
ETAPAS_FINAIS = [
    etapa_exportacao,
    etapa_historico,
    etapa_ia,
    etapa_dashboard,
]


# ===================== EXECUÇÃO =====================

def processar_arquivo(arquivo: Path) -> ContextoArquivo:
    logger.banner(f"ARQUIVO: {arquivo.name}")
    ctx = ContextoArquivo(arquivo=arquivo)
    try:
        for etapa in ETAPAS_POR_ARQUIVO:
            etapa(ctx)
            if ctx.parar:
                break
        if not ctx.parar:
            ctx.status = "processado"
            ctx.mensagem = (f"ok — {ctx.linhas_repetidas} linha(s) já existiam noutro ficheiro"
                            if ctx.linhas_repetidas else "ok")
            controle.atualizar(ctx.importacao_id, status="processado", mensagem=ctx.mensagem,
                               linhas_lidas=ctx.linhas_lidas, linhas_gravadas=ctx.linhas_gravadas)
            historico.registrar("processado", arquivo.name, ctx.importacao_id,
                                {"linhas_lidas": ctx.linhas_lidas, "linhas_gravadas": ctx.linhas_gravadas,
                                 "linhas_repetidas": ctx.linhas_repetidas})
            logger.info(f"✔ '{arquivo.name}' processado com sucesso")
    except Exception as e:
        ctx.status, ctx.mensagem = "erro", f"{type(e).__name__}: {e}"
        logger.erro(f"Falha ao processar '{arquivo.name}': {ctx.mensagem}")
        if ctx.importacao_id:
            controle.atualizar(ctx.importacao_id, status="erro", mensagem=ctx.mensagem)
        historico.registrar("erro", arquivo.name, ctx.importacao_id, ctx.mensagem)

    destino = {"processado": "processados", "duplicado": "duplicados"}.get(ctx.status, "erros")
    entrada.mover_arquivo(arquivo, destino)
    return ctx


def executar() -> ContextoExecucao:
    logger.banner("SISTEMA DE PROCESSAMENTO DE ARQUIVOS — INÍCIO")
    entrada.preparar_pastas()
    inicializar_banco()

    logger.titulo_etapa(1, "Novos Arquivos → Pasta de Entrada")
    arquivos = entrada.listar_novos_arquivos()
    execucao = ContextoExecucao()
    if not arquivos:
        logger.info("Nada para processar. Coloque arquivos em dados/entrada/ "
                    "(ou gere exemplos: python main.py exemplo)")
        return execucao

    for arquivo in arquivos:
        execucao.arquivos.append(processar_arquivo(arquivo))

    logger.banner("ETAPAS FINAIS (sobre os dados tratados)")
    if execucao.processados:
        for etapa in ETAPAS_FINAIS:
            try:
                etapa(execucao)
            except Exception as e:
                logger.erro(f"{etapa.__name__}: {type(e).__name__}: {e}")
                historico.registrar("erro", detalhe=f"{etapa.__name__}: {e}")
    else:
        etapa_historico(execucao)
        logger.info("Nenhum arquivo novo processado — exportação e IA não executadas.")
        etapa_dashboard(execucao)   # atualiza o painel (ex.: novos duplicados)

    if banco.nuvem_configurada():
        logger.info("☁ A guardar na nuvem…")
        logger.info("☁ Guardado na nuvem (Turso)" if banco.enviar_para_nuvem()
                    else f"☁ {banco.estado_nuvem().get('erro') or 'Nada novo para enviar'}")
    logger.banner("FIM DO PROCESSAMENTO")
    return execucao
