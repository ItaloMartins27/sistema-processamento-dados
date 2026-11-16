# Sistema de Processamento de Arquivos

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2.x-150458?logo=pandas&logoColor=white)
![SQLite](https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite&logoColor=white)
![IA](https://img.shields.io/badge/IA-Claude%20(opcional)-D97757)

Sistema em Python que **recebe arquivos, evita duplicados, limpa e classifica os dados, guarda tudo em SQL, exporta para os analistas e gera resumos com Inteligência Artificial**, com um **dashboard** para acompanhar tudo.

Foi construído a seguir o fluxograma do projeto. Cada caixa do fluxograma é uma pasta do código, e o sistema mostra no ecrã qual etapa está a executar.

### 🔗 [Ver o dashboard online (demonstração)](https://italomartins27.github.io/sistema-processamento-dados/)

![Dashboard — tema claro](docs/img/dashboard-claro.png)

---

## Fluxograma → código

```
                        NOVOS ARQUIVOS
                               │
                    [1] Pasta de Entrada                    src/etapa_01_entrada/
                               │
                 [2] Controle de Importação (BD)            src/etapa_02_controle_importacao/
                               │
              [3] Verificação de Duplicidade (Hash)         src/etapa_03_duplicidade/
                 ┌─────────────┴─────────────┐
          Já existe?                     Arquivo novo
       Não processar →                       │
  Registar no histórico        [4] Python / Power Query     src/etapa_04_leitura/
                                             │
                               [5] Tratamento e Limpeza     src/etapa_05_limpeza/
                                             │
                               [6] Classificação            src/etapa_06_classificacao/
                        Construção · Vendas · Estoque
                                             │
                               [7] Armazenamento em SQL     src/etapa_07_armazenamento/
                                             │
                                      Dados Tratados
                     ┌───────────────────────┴───────────────────────┐
           [8] Exportação TXT                          [9] Histórico / Auditoria
          src/etapa_08_exportacao/                    src/etapa_09_historico/
                                             │
                        [10] Inteligência Artificial         src/etapa_10_ia/
               Resumos · Consultas em texto natural · Classificação
                                             │
                        [11] Dashboard (painel visual)        src/etapa_11_dashboard/
```

## Como usar

```bash
git clone https://github.com/ItaloMartins27/sistema-processamento-dados.git
cd sistema-processamento-dados
pip install -r requirements.txt

python main.py exemplo              # cria arquivos de teste em dados/entrada/
python main.py                      # executa o fluxo completo (etapas 1 → 11)
python main.py dashboard --abrir    # abre o painel no navegador
```

Para usar os seus dados, coloque os arquivos (`.csv`, `.txt`, `.xlsx`, `.json`) em `dados/entrada/` e corra `python main.py`.

| Comando | O que faz |
|---|---|
| `python main.py` | Processa tudo o que está em `dados/entrada/` |
| `python main.py dashboard --abrir` | Gera e abre o painel visual |
| `python main.py importacoes` | Tabela do Controle de Importação |
| `python main.py historico` | Histórico completo (auditoria) |
| `python main.py auditoria vendas.csv` | Tudo o que aconteceu com um arquivo |
| `python main.py resumo` | Resumo automático (estatístico + IA) |
| `python main.py perguntar "total vendido por cliente?"` | Pergunta em português aos dados (IA gera o SQL) |
| `python main.py sql "SELECT * FROM dados_vendas"` | SQL direto (só leitura) |
| `python main.py status` | Mostra o que está ligado/desligado |

## Dashboard

O painel foi pensado para **o cliente final**, incluindo quem não tem costume de mexer com tecnologia. Usa linguagem simples, não tem termos técnicos e tem **tudo numa só página**, sem separadores. É gerado automaticamente no fim de cada `python main.py` em `saida/dashboard/index.html`: um único ficheiro HTML que funciona sem internet.

- **Saudação com resumo:** "Boa tarde! 3 ficheiros foram tratados e 15 registos ficaram organizados…"
- **Números principais clicáveis:** ficheiros recebidos, registos organizados, total em vendas (€), repetidos ignorados e pontos para rever. Cada um leva ao detalhe.
- **Áreas do negócio:** um cartão por área (Construção, Vendas, Estoque…) com ícone, totais e percentagem. Um clique abre os registos dessa área.
- **Precisa de atenção:** lista de avisos em linguagem simples (valores fora do normal, registos sem área, ficheiros repetidos ou com erro). Um clique mostra exatamente o que rever.
- **Os seus dados:** escolher a área, pesquisar, filtrar "só valores fora do normal" e **Descarregar para Excel**.
- **Atividade recente e resumo** em frases curtas, escritas pela IA quando está ligada.
- **Guia rápido "Como usar"** com 4 passos, mostrado na primeira visita.
- **Imprimir / guardar em PDF** e **modo claro/escuro**.
- **Animações suaves:** botões que sobem e brilham ao passar o rato, cartões que se levantam, números que contam até ao valor e barras que crescem. Respeita a opção "reduzir movimento" do sistema.

O título e o nome da empresa mostrados no topo mudam-se em `config/configuracoes.py` → `DASHBOARD`.

Cada categoria tem sempre a mesma cor: **Construção** laranja/terracota, **Vendas** verde-água, **Estoque** azul e **Outros** cinza. A paleta foi validada para daltonismo.

| Tema escuro | Explorar dados |
|---|---|
| ![Dashboard escuro](docs/img/dashboard-escuro.png) | ![Explorar dados](docs/img/dashboard-explorar.png) |

Há uma versão de demonstração, feita com os dados de exemplo, **online em [italomartins27.github.io/sistema-processamento-dados](https://italomartins27.github.io/sistema-processamento-dados/)** (ficheiro [`docs/index.html`](docs/index.html)).

## Estrutura de pastas

```
sistema_processamento/
├── main.py                           ← ponto de entrada (comandos)
├── requirements.txt                  ← bibliotecas
├── config/
│   └── configuracoes.py              ← ★ tudo o que se pode mudar está aqui
├── src/
│   ├── pipeline.py                   ← liga as etapas pela ordem do fluxograma
│   ├── comum/                        ← partilhado: logger, banco SQL, texto
│   ├── etapa_01_entrada/             ← pasta de entrada (listar/mover arquivos)
│   ├── etapa_02_controle_importacao/ ← tabela controle_importacao
│   ├── etapa_03_duplicidade/         ← hash SHA-256 do conteúdo
│   ├── etapa_04_leitura/             ← Python/Power Query: CSV, TXT, XLSX, JSON
│   ├── etapa_05_limpeza/             ← colunas, espaços, vazios, duplicados, números, datas, outliers
│   ├── etapa_06_classificacao/       ← Construção / Vendas / Estoque / outros
│   ├── etapa_07_armazenamento/       ← uma tabela SQL por categoria
│   ├── etapa_08_exportacao/          ← TXT para os analistas
│   ├── etapa_09_historico/           ← histórico e auditoria
│   ├── etapa_10_ia/                  ← resumos, consultas em texto natural, classificação
│   └── etapa_11_dashboard/           ← painel visual (dashboard.py + template.html)
├── dados/
│   ├── entrada/        ← coloque aqui os NOVOS ARQUIVOS
│   ├── processados/    ← arquivos tratados com sucesso
│   ├── duplicados/     ← arquivos repetidos (não processados)
│   └── erros/          ← arquivos que falharam
├── banco/sistema.db    ← banco SQL (criado na 1ª execução)
├── saida/
│   ├── txt/            ← exportações TXT (uma pasta por execução)
│   ├── resumos/        ← resumos automáticos
│   └── dashboard/      ← painel visual (index.html)
├── logs/               ← registo de cada execução
├── docs/               ← demonstração do dashboard e imagens do README
└── exemplos/           ← gerador de dados de teste
```

## O que cada etapa faz

| Etapa | Descrição |
|---|---|
| 1. Entrada | Procura arquivos novos em `dados/entrada/` e ignora extensões não aceites |
| 2. Controle | Regista cada arquivo no banco com o estado `recebido → processado / duplicado / erro` |
| 3. Duplicidade | Calcula o hash SHA-256 do **conteúdo**: um arquivo renomeado continua a ser detetado como repetido |
| 4. Leitura | Deteta sozinho o separador (`;` `,` tab `\|`) e o encoding, e lê Excel e JSON |
| 5. Limpeza | Padroniza nomes de colunas, tira espaços, remove linhas vazias e duplicadas, converte `1.234,50 €` → `1234.5`, uniformiza datas e marca outliers (IQR) sem os apagar |
| 6. Classificação | Usa a coluna `categoria` (se existir), depois palavras-chave e depois o nome do arquivo. O que sobra vai para `outros` |
| 7. SQL | Uma tabela por categoria, com `importacao_id` e `arquivo_origem` para rastrear cada linha. Colunas novas são acrescentadas sozinhas |
| 8. TXT | Um TXT por categoria (separado por tabulação, abre no Excel) |
| 9. Histórico | Todos os eventos com data/hora para consulta e auditoria |
| 10. IA | Resumos automáticos, perguntas em português e reclassificação das linhas em `outros` |
| 11. Dashboard | Painel HTML com indicadores, gráficos e tabelas |

## Como mudar, retirar ou acrescentar

| Quero… | Onde |
|---|---|
| Desligar uma etapa (ex.: IA, dashboard) | `config/configuracoes.py` → `ETAPAS_ATIVAS` → `False` |
| Retirar uma etapa de vez | `src/pipeline.py` → apagar a linha em `ETAPAS_POR_ARQUIVO` ou `ETAPAS_FINAIS` |
| Acrescentar uma etapa | criar `src/etapa_12_xxx/`, escrever `def etapa_xxx(ctx)` e acrescentá-la à lista em `pipeline.py` |
| Nova categoria (ex.: Financeiro) | `CATEGORIAS` em `configuracoes.py` (há um exemplo comentado). A tabela, o TXT e a cor no dashboard são criados sozinhos |
| Mudar palavras-chave | `CATEGORIAS[...]["palavras_chave"]` |
| Classificar pelo nome do arquivo | `PRIORIZAR_NOME_DO_ARQUIVO = True` |
| Desligar um passo de limpeza | `LIMPEZA` em `configuracoes.py` |
| Novo passo de limpeza | `src/etapa_05_limpeza/limpeza.py` → nova função + `PASSOS_LIMPEZA` |
| Novo formato de arquivo | `src/etapa_04_leitura/leitor.py` → `LEITORES` + `EXTENSOES_ACEITAS` |
| Trocar SQLite por outro banco | só `src/comum/banco.py` → `conectar()` |
| Mudar cores do dashboard | `src/etapa_11_dashboard/dashboard.py` → `CORES_FIXAS` |
| Novo gráfico no dashboard | dados em `coletar_dados()` + desenho em `template.html` |
| Trocar modelo de IA | `IA["modelo"]` em `configuracoes.py` |

## Banco de dados

| Tabela | Etapa | Conteúdo |
|---|---|---|
| `controle_importacao` | 2 | um registo por arquivo: hash, estado, linhas lidas/gravadas |
| `historico` | 9 | todos os eventos com data/hora (auditoria) |
| `dados_construcao`, `dados_vendas`, `dados_estoque`, `dados_outros` | 7 | dados tratados, com origem de cada linha |

## Power Query

Se a equipa preferir preparar os dados no Excel/Power BI, basta o Power Query **exportar o resultado para `dados/entrada/`**. O sistema trata esse arquivo como qualquer outro.

## Inteligência Artificial (opcional)

Usa o Claude (Anthropic). Para ativar:

```bash
pip install anthropic
export ANTHROPIC_API_KEY="a-sua-chave"
```

- **Resumos automáticos:** estatísticas locais + resumo escrito pela IA → `saida/resumos/`.
- **Consultas em texto natural:** a pergunta é convertida em SQL e executada em **modo só-leitura**.
- **Classificação automática:** as linhas que ficaram em `outros` são movidas para a categoria certa.

Sem a biblioteca ou sem chave, o sistema **continua a funcionar em modo local** (estatísticas e regras), e o dashboard indica "IA em modo local".

## Tecnologias

Python · pandas · SQLite · openpyxl · HTML/CSS/JavaScript (dashboard sem dependências) · Anthropic Claude API (opcional)
