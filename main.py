"""
PONTO DE ENTRADA DO SISTEMA

  python main.py                      → processa os arquivos de dados/entrada/
  python main.py exemplo              → cria arquivos de exemplo em dados/entrada/
  python main.py importacoes          → lista o controle de importação
  python main.py historico            → mostra o histórico (auditoria)
  python main.py auditoria <arquivo>  → tudo o que aconteceu com um arquivo
  python main.py resumo               → gera um resumo automático (IA ou local)
  python main.py perguntar "..."      → pergunta em português aos dados (IA)
  python main.py sql "SELECT ..."     → consulta SQL direta (só leitura)
  python main.py status               → mostra o que está ligado/desligado
  python main.py dashboard [--abrir]  → gera o painel visual (saida/dashboard/index.html)
"""
import argparse
import sys

import pandas as pd

from config import configuracoes as cfg
from src import pipeline
from src.comum import logger
from src.comum.banco import inicializar_banco
from src.etapa_01_entrada.entrada import preparar_pastas
from src.etapa_02_controle_importacao import controle
from src.etapa_09_historico import historico
from src.etapa_10_ia import cliente_ia, consultas_texto, resumos
from src.etapa_11_dashboard import dashboard

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)
pd.set_option("display.max_colwidth", 60)


def mostrar_status():
    logger.banner("CONFIGURAÇÃO ATUAL")
    for etapa, ativa in cfg.ETAPAS_ATIVAS.items():
        print(f"  {'✔' if ativa else '✖'} {etapa}")
    print(f"\n  Categorias: {', '.join(v['nome'] for v in cfg.CATEGORIAS.values())} (+ {cfg.CATEGORIA_PADRAO})")
    disponivel, motivo = cliente_ia.ia_disponivel()
    print(f"  IA: {'disponível' if disponivel else 'modo local'} — {motivo}")
    print(f"  Banco: {cfg.BANCO_DADOS}")


def main():
    parser = argparse.ArgumentParser(description="Sistema de processamento de arquivos")
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("processar")
    sub.add_parser("exemplo")
    sub.add_parser("status")
    sub.add_parser("resumo")
    p = sub.add_parser("importacoes"); p.add_argument("-n", type=int, default=20)
    p = sub.add_parser("historico"); p.add_argument("-n", type=int, default=30); p.add_argument("--tipo")
    p = sub.add_parser("auditoria"); p.add_argument("arquivo_ou_hash")
    p = sub.add_parser("perguntar"); p.add_argument("pergunta")
    p = sub.add_parser("sql"); p.add_argument("consulta")
    p = sub.add_parser("dashboard"); p.add_argument("--abrir", action="store_true")
    args = parser.parse_args()

    preparar_pastas()
    inicializar_banco()

    comando = args.comando or "processar"
    if comando == "processar":
        pipeline.executar()
    elif comando == "exemplo":
        from exemplos.gerar_dados_exemplo import gerar
        gerar()
    elif comando == "status":
        mostrar_status()
    elif comando == "importacoes":
        print(controle.listar_importacoes(args.n).to_string(index=False))
    elif comando == "historico":
        print(historico.listar(args.n, args.tipo).to_string(index=False))
    elif comando == "auditoria":
        print(historico.auditoria_arquivo(args.arquivo_ou_hash).to_string(index=False))
    elif comando == "resumo":
        caminho = resumos.gerar_resumos()
        if caminho:
            print("\n" + caminho.read_text(encoding="utf-8"))
    elif comando == "perguntar":
        _, resultado = consultas_texto.perguntar_aos_dados(args.pergunta)
        if resultado is not None:
            print(resultado.to_string(index=False))
    elif comando == "dashboard":
        dashboard.gerar(abrir=args.abrir)
    elif comando == "sql":
        try:
            print(consultas_texto.executar_sql(args.consulta).to_string(index=False))
        except Exception as e:
            logger.erro(str(e))
            sys.exit(1)


if __name__ == "__main__":
    main()
