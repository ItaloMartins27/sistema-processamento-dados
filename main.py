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

  PAINEL COM SERVIDOR LOCAL (só no seu computador)
  python main.py painel               → abre o painel em modo CONSULTA (cliente)
  python main.py painel --dev         → abre o painel em modo DESENVOLVEDOR (pode editar)

  BASE DE DADOS PELA LINHA DE COMANDO (desenvolvedor)
  python main.py tabelas                               → lista as tabelas
  python main.py ver dados_vendas [-n 20]              → mostra registos (com o nº de cada um)
  python main.py editar dados_vendas 3 cliente="Ana"   → altera o registo nº 3
  python main.py inserir dados_estoque descricao=Cimento stock_atual=40
  python main.py apagar dados_outros 2                 → apaga o registo nº 2 (pede confirmação)
  python main.py executar "UPDATE dados_vendas SET ..."→ executa SQL de alteração (pede confirmação)
  python main.py desfazer 57                           → anula a edição nº 57 do histórico
  python main.py renomear-area teclados "Periféricos"  → muda o nome de uma área no painel

  RECOMEÇAR (guarda sempre uma cópia da base antiga em banco/copias/)
  python main.py recomecar                             → base vazia (ex.: tirar os dados de exemplo)
  python main.py recomecar --reimportar                → base vazia + volta a tratar os ficheiros já processados

  BASE DE DADOS NA NUVEM (Turso — configure o ficheiro .env, ver README)
  python main.py nuvem                                 → mostra se está na nuvem e o último envio
  python main.py nuvem --guardar                       → envia já as alterações
  python main.py nuvem --enviar-local                  → passa a base deste computador para a nuvem
  python main.py historico --tipo edicao_manual        → lista as edições (e o nº de cada uma)
"""
import argparse
import sys

import pandas as pd

from config import configuracoes as cfg
from src import pipeline
from src.comum import areas, logger
from src.comum import editor_dados
from src.comum import banco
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
    print(f"\n  Áreas conhecidas: {', '.join(areas.listar().values()) or '(nenhuma — são criadas pelos ficheiros)'}")
    print(f"  Áreas novas: criadas a partir do nome/conteúdo de cada ficheiro (modo: {cfg.CLASSIFICAR_POR})")
    disponivel, motivo = cliente_ia.ia_disponivel()
    print(f"  IA: {'disponível' if disponivel else 'modo local'} — {motivo}")
    print(f"  Banco: {cfg.BANCO_DADOS}")


def _pares(textos: list[str]) -> dict:
    """['cliente=Ana', 'valor=10'] → {'cliente': 'Ana', 'valor': '10'}"""
    valores = {}
    for t in textos:
        if "=" not in t:
            raise ValueError(f"Use o formato coluna=valor (recebido: '{t}').")
        coluna, valor = t.split("=", 1)
        valores[coluna.strip()] = valor
    return valores


def _confirmar(pergunta: str, sim: bool) -> bool:
    if sim:
        return True
    return input(f"{pergunta} [s/N] ").strip().lower() in ("s", "sim", "y")


def _mostrar_linhas(linhas: list[dict]) -> None:
    if not linhas:
        print("  (sem registos)")
        return
    df = pd.DataFrame(linhas).rename(columns={"_rowid": "nº"})
    print(df.to_string(index=False))


def comando_nuvem(args) -> None:
    """python main.py nuvem [--guardar | --enviar-local]"""
    if not banco.nuvem_configurada():
        logger.banner("BASE DE DADOS: LOCAL (só neste computador)")
        print("  Para guardar na nuvem (Turso), crie o ficheiro .env com:\n"
              "    TURSO_DATABASE_URL=libsql://<a-sua-base>.turso.io\n"
              "    TURSO_AUTH_TOKEN=<a-sua-chave>\n"
              "  e instale a biblioteca:  pip install pyturso      (passo a passo no README)")
        return
    if args.enviar_local:
        logger.banner("A ENVIAR A BASE LOCAL PARA A NUVEM")
        for tabela, n in banco.migrar_local_para_nuvem().items():
            print(f"  {tabela:<34} {n}")
    else:
        with banco.conexao(somente_leitura=True):
            pass                                     # liga e recebe as novidades
        if args.guardar:
            banco.enviar_para_nuvem(forcar=True)
    e = banco.estado_nuvem()
    logger.banner(f"BASE DE DADOS: NA NUVEM (Turso · {e['base']})")
    print(f"  Último envio:   {e['ultimo_envio'] or '—'}")
    print(f"  Última receção: {e['ultima_rececao'] or '—'}")
    if e["erro"]:
        print(f"  ⚠ {e['erro']}")


def recomecar(reimportar: bool, sim: bool) -> None:
    """Começa com uma base vazia. A base antiga NÃO é apagada: vai para banco/copias/."""
    import shutil
    from datetime import datetime
    processados = sorted(p for p in cfg.PASTAS["processados"].glob("*") if p.is_file() and not p.name.startswith("."))
    onde = "na NUVEM (Turso) e neste computador" if banco.nuvem_configurada() else "neste computador"
    aviso = f"A base de dados atual vai ser guardada em banco/copias/ e o sistema fica vazio ({onde})."
    if reimportar:
        aviso += f" Os {len(processados)} ficheiro(s) já processados voltam a ser tratados."
    if not _confirmar(aviso + " Continuar?", sim):
        print("Cancelado.")
        return
    copias = cfg.PASTAS["banco"] / "copias"
    copias.mkdir(parents=True, exist_ok=True)
    destino = copias / f"sistema_{datetime.now():%Y-%m-%d_%H%M%S}.db"
    banco.copia_de_seguranca(destino)
    if destino.exists():
        logger.info(f"Cópia da base antiga: {destino.relative_to(cfg.RAIZ)}")
    if banco.nuvem_configurada():
        banco.apagar_tudo()                      # esvazia a base na nuvem (a cópia ficou guardada)
    elif cfg.BANCO_DADOS.exists():
        cfg.BANCO_DADOS.unlink()
    inicializar_banco()
    if reimportar:
        for ficheiro in processados:
            shutil.move(str(ficheiro), cfg.PASTAS["entrada"] / ficheiro.name)
        pipeline.executar()
    else:
        dashboard.gerar()
    logger.info("Recomeçado ✔")


def comandos_base(args) -> None:
    c = args.comando
    if c == "tabelas":
        for t in editor_dados.listar_tabelas():
            print(f"  {t['nome']:<22} {t['rotulo']:<24} {t['total']:>6} registos  {'(editável)' if t['editavel'] else '(só consulta)'}")
    elif c == "ver":
        dados = editor_dados.ler_tabela(args.tabela, limite=args.n)
        print(f"{dados['rotulo']} — {dados['total']} registos (a mostrar até {args.n})\n")
        _mostrar_linhas(dados["linhas"])
    elif c == "editar":
        linha = editor_dados.atualizar_registo(args.tabela, args.registo, _pares(args.valores), origem="linha de comando")
        logger.info(f"Registo nº {args.registo} alterado ✔")
        _mostrar_linhas([linha])
    elif c == "inserir":
        linha = editor_dados.inserir_registo(args.tabela, _pares(args.valores), origem="linha de comando")
        logger.info(f"Registo nº {linha['_rowid']} criado ✔")
        _mostrar_linhas([linha])
    elif c == "apagar":
        if _confirmar(f"Apagar o registo nº {args.registo} de '{args.tabela}'? Não pode ser desfeito.", args.sim):
            editor_dados.apagar_registo(args.tabela, args.registo, origem="linha de comando")
            logger.info(f"Registo nº {args.registo} apagado ✔")
        else:
            print("Cancelado.")
    elif c == "desfazer":
        r = editor_dados.desfazer(args.historico_id, origem="linha de comando")
        logger.info(f"Edição nº {args.historico_id} desfeita ✔ ({r['acao']} em {r['tabela']}, registo nº {r['registo']})")
    elif c == "renomear-area":
        editor_dados.renomear_area(args.chave, args.nome, origem="linha de comando")
        logger.info(f"Área '{args.chave}' agora chama-se “{args.nome}” ✔")
    elif c == "executar":
        if not args.sql.strip().lower().startswith(("select", "with")) and \
                not _confirmar("Esta instrução vai ALTERAR a base de dados. Continuar?", args.sim):
            print("Cancelado.")
            return
        resultado = editor_dados.executar_sql(args.sql, origem="linha de comando")
        if resultado["tipo"] == "leitura":
            _mostrar_linhas(resultado["linhas"])
        else:
            logger.info(f"{resultado['linhas_alteradas']} linha(s) alterada(s) ✔")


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
    p = sub.add_parser("painel"); p.add_argument("--dev", action="store_true"); p.add_argument("--porta", type=int, default=8000)
    p.add_argument("--nao-abrir", action="store_true")
    sub.add_parser("tabelas")
    p = sub.add_parser("ver"); p.add_argument("tabela"); p.add_argument("-n", type=int, default=30)
    p = sub.add_parser("editar"); p.add_argument("tabela"); p.add_argument("registo", type=int); p.add_argument("valores", nargs="+")
    p = sub.add_parser("inserir"); p.add_argument("tabela"); p.add_argument("valores", nargs="+")
    p = sub.add_parser("apagar"); p.add_argument("tabela"); p.add_argument("registo", type=int); p.add_argument("--sim", action="store_true")
    p = sub.add_parser("executar"); p.add_argument("sql"); p.add_argument("--sim", action="store_true")
    p = sub.add_parser("desfazer"); p.add_argument("historico_id", type=int)
    p = sub.add_parser("renomear-area"); p.add_argument("chave"); p.add_argument("nome")
    p = sub.add_parser("nuvem"); p.add_argument("--enviar-local", action="store_true"); p.add_argument("--guardar", action="store_true")
    p = sub.add_parser("recomecar"); p.add_argument("--reimportar", action="store_true"); p.add_argument("--sim", action="store_true")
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
    elif comando == "painel":
        from src.etapa_11_dashboard import servidor
        servidor.iniciar(modo_dev=args.dev, porta=args.porta, abrir=not args.nao_abrir)
    elif comando == "nuvem":
        comando_nuvem(args)
    elif comando == "recomecar":
        recomecar(args.reimportar, args.sim)
    elif comando in ("tabelas", "ver", "editar", "inserir", "apagar", "executar", "desfazer", "renomear-area"):
        try:
            comandos_base(args)
        except (ValueError, *banco.ERROS_BANCO) as e:
            logger.erro(str(e))
            sys.exit(1)
    elif comando == "sql":
        try:
            print(consultas_texto.executar_sql(args.consulta).to_string(index=False))
        except Exception as e:
            logger.erro(str(e))
            sys.exit(1)


if __name__ == "__main__":
    main()
