"""
=====================================================================
 CONFIGURAÇÕES CENTRAIS DO SISTEMA
=====================================================================
Este é o ÚNICO ficheiro que precisa de alterar no dia a dia.

 - Ligar/desligar etapas do fluxograma ........ ETAPAS_ATIVAS
 - Mudar regras de limpeza ...................... LIMPEZA
 - Acrescentar/remover categorias ............... CATEGORIAS
 - Configurar a Inteligência Artificial ......... IA
 - Mudar pastas / nome do banco ................. PASTAS / BANCO_DADOS
=====================================================================
"""
from pathlib import Path

# ------------------------------------------------------------------
# PASTAS DO PROJETO (criadas automaticamente se não existirem)
# ------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent.parent

PASTAS = {
    "entrada": RAIZ / "dados" / "entrada",          # onde chegam os NOVOS ARQUIVOS
    "processados": RAIZ / "dados" / "processados",  # arquivos já tratados com sucesso
    "duplicados": RAIZ / "dados" / "duplicados",    # arquivos repetidos (não processados)
    "erros": RAIZ / "dados" / "erros",              # arquivos que deram erro
    "saida_txt": RAIZ / "saida" / "txt",            # exportação para os analistas
    "saida_resumos": RAIZ / "saida" / "resumos",    # resumos automáticos (IA)
    "saida_dashboard": RAIZ / "saida" / "dashboard", # painel visual (Etapa 11)
    "banco": RAIZ / "banco",                        # banco de dados SQL
    "logs": RAIZ / "logs",                          # registo de execução
}

BANCO_DADOS = PASTAS["banco"] / "sistema.db"

# ------------------------------------------------------------------
# ETAPAS DO FLUXOGRAMA  (True = executa | False = salta a etapa)
# ------------------------------------------------------------------
ETAPAS_ATIVAS = {
    "verificar_duplicidade": True,   # Etapa 3
    "limpeza": True,                 # Etapa 5
    "classificacao": True,           # Etapa 6
    "armazenamento_sql": True,       # Etapa 7
    "exportacao_txt": True,          # Etapa 8
    "historico": True,               # Etapa 9 (relatório no fim)
    "integracao_ia": True,           # Etapa 10
    "dashboard": True,               # Etapa 11 (painel HTML em saida/dashboard/)
}

# Depois de processar, mover o arquivo para dados/processados (ou duplicados/erros)?
MOVER_ARQUIVOS_APOS_PROCESSO = True

# ------------------------------------------------------------------
# ETAPA 1 / 4 — ENTRADA E LEITURA
# ------------------------------------------------------------------
# Para aceitar um novo formato: acrescente aqui E crie o leitor em
# src/etapa_04_leitura/leitor.py (dicionário LEITORES).
EXTENSOES_ACEITAS = [".csv", ".txt", ".xlsx", ".xls", ".json"]
ENCODINGS_TENTATIVA = ["utf-8", "utf-8-sig", "latin-1"]

# ------------------------------------------------------------------
# ETAPA 5 — TRATAMENTO E LIMPEZA
# ------------------------------------------------------------------
LIMPEZA = {
    "padronizar_colunas": True,     # "Descrição Produto" -> "descricao_produto"
    "remover_espacos": True,        # "  Lisboa " -> "Lisboa"
    "remover_linhas_vazias": True,
    "remover_duplicados": True,     # linhas repetidas dentro do arquivo
    "converter_numeros": True,      # "1.234,50 €" -> 1234.5
    "converter_datas": True,        # colunas cujo nome contém uma palavra abaixo
    "marcar_outliers": True,        # cria a coluna "outlier" (método IQR)
    "preencher_texto_vazio": "",    # None = deixa vazio (NULL)
}
PALAVRAS_COLUNA_DATA = ["data", "dt_", "date"]
OUTLIER_FATOR_IQR = 1.5             # 1.5 = padrão; 3.0 = só outliers extremos

# ------------------------------------------------------------------
# ETAPA 6 — CLASSIFICAÇÃO POR CATEGORIA
# ------------------------------------------------------------------
# Para CRIAR uma categoria nova basta acrescentar um bloco aqui.
# O sistema cria sozinho a tabela "dados_<chave>" no banco e o TXT.
# Para RETIRAR uma categoria, apague (ou comente) o bloco.
CATEGORIAS = {
    "construcao": {
        "nome": "Construção",
        "palavras_chave": ["cimento", "tijolo", "areia", "obra", "telha", "ferro",
                           "argamassa", "construcao", "betao", "azulejo"],
    },
    "vendas": {
        "nome": "Vendas",
        "palavras_chave": ["venda", "cliente", "fatura", "pedido", "desconto",
                           "recibo", "vendedor"],
    },
    "estoque": {
        "nome": "Estoque",
        "palavras_chave": ["estoque", "stock", "armazem", "inventario", "lote",
                           "reposicao", "prateleira", "fornecedor"],
    },
    # "financeiro": {
    #     "nome": "Financeiro",
    #     "palavras_chave": ["pagamento", "banco", "juros", "despesa"],
    # },
}
CATEGORIA_PADRAO = "outros"      # quando nenhuma palavra-chave é encontrada
COLUNA_CATEGORIA = "categoria"   # se o arquivo já tiver esta coluna, ela é respeitada
# True  → se o NOME do arquivo indicar a categoria (ex.: "vendas_novembro.csv"),
#         todas as linhas desse arquivo vão para essa categoria.
# False → cada linha é classificada pelo seu conteúdo (ex.: venda de cimento → Construção).
PRIORIZAR_NOME_DO_ARQUIVO = False

# ------------------------------------------------------------------
# ETAPA 8 — EXPORTAÇÃO TXT
# ------------------------------------------------------------------
TXT_SEPARADOR = "\t"             # tabulação (abre bem no Excel)

# ------------------------------------------------------------------
# ETAPA 11 — DASHBOARD (o que o cliente vê)
# ------------------------------------------------------------------
DASHBOARD = {
    "titulo": "Painel de Gestão",
    "empresa": "",          # ex.: "Construções Silva, Lda." (aparece no topo do painel)
    # Pode o cliente (modo consulta) arrastar ficheiros novos para o painel?
    # True  = sim, o painel importa e trata os ficheiros sozinho
    # False = só o desenvolvedor (python main.py painel --dev) pode importar
    "importar_no_modo_consulta": True,
    "tamanho_maximo_mb": 50,   # tamanho máximo de cada ficheiro enviado pelo painel
}

# ------------------------------------------------------------------
# ETAPA 10 — INTEGRAÇÃO COM INTELIGÊNCIA ARTIFICIAL (Claude)
# ------------------------------------------------------------------
# Sem a biblioteca "anthropic" ou sem chave (ANTHROPIC_API_KEY), o sistema
# continua a funcionar em MODO LOCAL (estatísticas e regras, sem IA).
IA = {
    "ativa": True,
    "modelo": "claude-opus-5-5",
    "max_tokens": 16000,
    "esforco": "medium",                 # low | medium | high
    "usar_fallback_servidor": True,      # se o modelo recusar, tenta outro automaticamente
    "resumos_automaticos": True,
    "classificacao_automatica": True,    # reclassifica linhas que ficaram em "outros"
    "max_linhas_classificacao": 100,     # limite por execução (controla custo)
    "linhas_amostra_resumo": 15,
}
