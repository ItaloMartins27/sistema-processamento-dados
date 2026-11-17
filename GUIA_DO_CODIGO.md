# Guia do código

Este guia ajuda a **ler, perceber e alterar** o código do projeto no VS Code.
O [README](README.md) explica *o que* o sistema faz. Este guia explica *onde* está cada coisa e *como* mexer.

---

## 1. Abrir no VS Code

1. Abra o VS Code → **File → Open Workspace from File…** → escolha `sistema_processamento.code-workspace`.
2. Aceite instalar as **extensões recomendadas**:
   - **Python**: correr e depurar o código;
   - **SQLite Viewer**: abrir `banco/sistema.db` e ver as tabelas;
   - **Rainbow CSV**: colorir os ficheiros CSV;
   - **Data Wrangler**: ver tabelas de dados.
3. Escolha o Python: **⌘/Ctrl+Shift+P → "Python: Select Interpreter"**. Se já usou o `Abrir Painel`, escolha `.venv`.
4. Instale as bibliotecas (só na primeira vez): **Terminal → Run Task… → Instalar bibliotecas**.

### Correr sem escrever comandos

| Onde | O que tem |
|---|---|
| **Run and Debug** (⌘/Ctrl+Shift+D), depois **F5** | ① Processar ficheiros · ② Criar exemplos · ③ Painel consulta · ④ Painel desenvolvedor · ⑤ Dashboard estático · ⑥ Testes |
| **Terminal → Run Task…** | Instalar bibliotecas, processar, ver estado, ver tabelas, ver histórico, correr testes |
| **Testing** (ícone do frasco) | Os 38 testes, cada um com botão ▶ para correr sozinho |

> **Ver uma etapa a acontecer:**
> 1. Abra, por exemplo, [`src/etapa_05_limpeza/limpeza.py`](src/etapa_05_limpeza/limpeza.py).
> 2. Clique à esquerda do número de uma linha para pôr uma **bolinha vermelha** (ponto de paragem).
> 3. Corra **① Processar ficheiros**.
>
> O programa pára nessa linha e pode ver os dados (`df`) no painel **Variables**.

### Atalhos úteis para navegar

| Atalho (Mac / Windows) | Para quê |
|---|---|
| ⌘P / Ctrl+P | Abrir um ficheiro pelo nome (ex.: `limpeza`) |
| ⌘⇧O / Ctrl+Shift+O | Lista das funções do ficheiro aberto |
| F12 | Ir para onde a função está escrita |
| ⇧F12 / Shift+F12 | Ver onde a função é usada |
| ⌘⇧F / Ctrl+Shift+F | Procurar texto em todo o projeto |
| ⌘⇧V / Ctrl+Shift+V | Ver este guia formatado |

---

## 2. Por onde começar a ler

Leia por esta ordem. Cada ficheiro começa com um comentário que explica o que faz.

| # | Ficheiro | Porquê |
|---|---|---|
| 1 | [`config/configuracoes.py`](config/configuracoes.py) | **O único ficheiro que precisa no dia a dia.** Liga e desliga etapas e define categorias, limpeza, IA e painel |
| 2 | [`main.py`](main.py) | A porta de entrada: cada comando (`python main.py …`) e o que chama |
| 3 | [`src/pipeline.py`](src/pipeline.py) | **O fluxograma em código.** Liga as etapas 1 → 11 pela ordem |
| 4 | `src/etapa_01_…` até `src/etapa_11_…` | Uma pasta por caixa do fluxograma |
| 5 | [`src/comum/`](src/comum/) | Ferramentas partilhadas: banco SQL, registo no ecrã e edição da base |
| 6 | [`tests/`](tests/) | Exemplos de uso de cada parte, que também provam que funciona |

---

## 3. Mapa do projeto

```
sistema_processamento/
│
├── config/configuracoes.py      ★ TUDO o que se pode mudar sem programar
├── main.py                      ★ comandos: processar, painel, editar, desfazer…
│
├── src/
│   ├── pipeline.py              ★ o fluxograma: lista de etapas pela ordem
│   │
│   ├── etapa_01_entrada/        entrada.py ............. ler dados/entrada/, receber ficheiros do painel, mover no fim
│   ├── etapa_02_controle_…/     controle.py ............ tabela controle_importacao (cada ficheiro recebido)
│   ├── etapa_03_duplicidade/    duplicidade.py ......... "impressão digital" (hash SHA-256) para detetar repetidos
│   ├── etapa_04_leitura/        leitor.py .............. lê CSV, TXT, Excel e JSON → tabela pandas
│   ├── etapa_05_limpeza/        limpeza.py ............. cada passo de limpeza é uma função
│   ├── etapa_06_classificacao/  classificador.py ....... decide a área de cada linha (palavras-chave)
│   ├── etapa_07_armazenamento/  armazenamento.py ....... grava no SQL (uma tabela por área)
│   ├── etapa_08_exportacao/     exportar_txt.py ........ ficheiros TXT para os analistas
│   ├── etapa_09_historico/      historico.py ........... regista tudo o que acontece (auditoria)
│   ├── etapa_10_ia/             cliente_ia.py .......... ligação à IA (Claude), com modo local de reserva
│   │                            resumos.py ............. resumo automático dos dados
│   │                            consultas_texto.py ..... pergunta em português → SQL
│   │                            classificacao_ia.py .... a IA arruma o que ficou em "outros"
│   ├── etapa_11_dashboard/      dashboard.py ........... junta os números e cria o HTML do painel
│   │                            template.html .......... aspeto do painel (estilo + estrutura + JavaScript)
│   │                            servidor.py ............ servidor local: importar, editar, desfazer
│   │
│   └── comum/                   banco.py ............... ligação à base (local ou nuvem Turso) e criação das tabelas
│                                areas.py ............... áreas criadas a partir dos ficheiros (nomes, acentos)
│                                editor_dados.py ........ ler / alterar / desfazer registos (com regras)
│                                logger.py .............. mostra no ecrã e guarda em logs/
│                                texto.py ............... normalizar texto e nomes de colunas
│
├── tests/                       testes automáticos (python -m pytest)
├── exemplos/                    gerador de ficheiros de exemplo "sujos"
├── docs/                        demonstração do painel e imagens do README
│
├── dados/   entrada/ processados/ duplicados/ erros/     ← criados ao usar
├── banco/sistema.db                                       ← criado ao usar
├── saida/   txt/ resumos/ dashboard/                      ← criados ao usar
└── logs/                                                  ← criados ao usar
```

As pastas `dados/`, `banco/`, `saida/` e `logs/` têm os **seus** dados e não vão para o GitHub.

---

## 4. Como as peças se ligam

```
          main.py ──────────────┬──────────────────────────────┐
             │                  │                              │
     "processar"           "painel"                 "editar / desfazer …"
             │                  │                              │
             ▼                  ▼                              ▼
     src/pipeline.py    etapa_11_dashboard/servidor.py   comum/editor_dados.py
             │             │        │        │                 │
   etapas 1 → 11           │   arrastar   editar ──────────────┘
   (uma pasta cada)        │   ficheiro   desfazer
             │             │        │
             │             │        └──► pipeline.executar()   (o mesmo fluxograma)
             ▼             ▼
      comum/banco.py ◄── dashboard.py ──► template.html  (os dados entram em "const D")
      (SQLite)                │
                              └──► saida/dashboard/index.html  (ficheiro para o cliente)
```

**Ideias principais:**
- **Uma porta para o banco.** Todo o acesso ao SQL passa por `conexao()` em [`comum/banco.py`](src/comum/banco.py). É lá que se decide se a base está neste computador (SQLite) ou na nuvem (Turso, quando existe o `.env`), e nada mais no sistema precisa de saber.
- **Uma porta para editar.** O painel, a linha de comando e o seu código usam todos [`comum/editor_dados.py`](src/comum/editor_dados.py), por isso as regras são sempre as mesmas: auditoria protegida, validação de números, registo no histórico e desfazer.
- **O painel é um só ficheiro HTML.** O [`dashboard.py`](src/etapa_11_dashboard/dashboard.py) recolhe os números em Python e coloca-os dentro do [`template.html`](src/etapa_11_dashboard/template.html), no lugar de `/*__DADOS__*/null`. O JavaScript lê-os da variável `D`.

---

## 5. A viagem de um ficheiro (passo a passo no código)

Exemplo: `vendas.csv` é colocado em `dados/entrada/` ou arrastado para o painel.

| Etapa | Função chamada | O que acontece |
|---|---|---|
| — | `pipeline.executar()` | Prepara as pastas e o banco, e procura ficheiros novos |
| 1 | `entrada.listar_novos_arquivos()` | Encontra `vendas.csv` (as extensões aceites estão na config) |
| 2 | `controle.registrar_recebimento()` | Cria a linha nº X em `controle_importacao`, com status "recebido" |
| 3 | `duplicidade.verificar()` | Calcula o hash. **Se já existir, pára aqui** e vai para `duplicados/` |
| 4 | `leitor.ler_arquivo()` | Deteta o separador e o encoding (Excel: junta todas as folhas) → tabela pandas (`ctx.df`) |
| 5 | `limpeza.limpar()` | Corre cada passo de `PASSOS_LIMPEZA`, por ordem |
| 6 | `classificador.classificar()` | Decide a área do ficheiro, criando-a a partir do nome se for nova (`areas.area_do_nome()`) → `ctx.dados_por_categoria` |
| 7 | `armazenamento.salvar()` | Calcula a impressão digital de cada linha (`hash_linha`), salta as que já existem e grava em `dados_vendas`, … |
| — | `entrada.mover_arquivo()` | Move para `processados/` (ou `erros/` se falhou) |
| 8 | `exportar_txt.exportar()` | Cria `saida/txt/<data>/vendas.txt` |
| 9 | `historico.resumo_execucao()` | Mostra a tabela-resumo no ecrã |
| 10 | `classificacao_ia` + `resumos` | Arruma os "outros" e escreve o resumo (IA ou local) |
| 11 | `dashboard.gerar()` | Atualiza `saida/dashboard/index.html` |

Tudo o que um ficheiro "sabe" enquanto passa pelas etapas está no objeto `ContextoArquivo` (`ctx`), definido no topo de [`src/pipeline.py`](src/pipeline.py).

---

## 6. "Quero mudar…" → onde mexer

| Quero… | Ficheiro | O quê |
|---|---|---|
| Ligar ou desligar uma etapa | `config/configuracoes.py` | `ETAPAS_ATIVAS` → `True` / `False` |
| Criar uma área nova | — | Não é preciso: basta inserir o ficheiro (ex.: `compras_dez.xlsx` cria "Compras") |
| Mudar o nome de uma área | linha de comando | `python main.py renomear-area <chave> "Novo nome"` |
| Como o nome do ficheiro vira nome de área | `src/comum/areas.py` | `area_do_nome()`, `PALAVRAS_VAZIAS`, `MESES`, `ACENTOS` |
| Ícone de uma área | `src/etapa_11_dashboard/template.html` | `ICONE_AREA` (escolhe pelo nome da área) |
| Área conhecida com palavras-chave | `config/configuracoes.py` | Bloco em `CATEGORIAS` (opcional) |
| Tirar os dados de exemplo | linha de comando | `python main.py recomecar` (guarda uma cópia da base antiga) |
| Mudar as palavras que classificam | `config/configuracoes.py` | `CATEGORIAS[...]["palavras_chave"]` |
| Classificar cada linha em vez do ficheiro inteiro | `config/configuracoes.py` | `CLASSIFICAR_POR = "linha"` |
| Ler só a primeira folha dos Excel | `config/configuracoes.py` | `EXCEL_LER_TODAS_AS_FOLHAS = False` |
| Aceitar linhas repetidas entre ficheiros | `config/configuracoes.py` | `DUPLICADOS_ENTRE_FICHEIROS = "permitir"` |
| Mudar o que conta para "linha igual" | `src/etapa_07_armazenamento/armazenamento.py` | `FORA_DO_HASH` (colunas ignoradas na comparação) |
| Mudar o formato do "Descarregar para Excel" | `src/comum/editor_dados.py` | `exportar_csv()` |
| Aceitar um formato novo de ficheiro | `config` → `EXTENSOES_ACEITAS` **e** `src/etapa_04_leitura/leitor.py` | Escrever `ler_xxx()` e juntá-la ao dicionário `LEITORES` |
| Desligar um passo de limpeza | `config/configuracoes.py` | `LIMPEZA` → `False` |
| Criar um passo de limpeza novo | `src/etapa_05_limpeza/limpeza.py` | `def meu_passo(df): return df, "mensagem"` e juntar a `PASSOS_LIMPEZA` |
| Ser mais/menos rigoroso com "valores fora do normal" | `config/configuracoes.py` | `OUTLIER_FATOR_IQR` (3.0 = só extremos) |
| Acrescentar uma etapa nova ao fluxograma | `src/etapa_12_nome/` + `src/pipeline.py` | Criar a função `etapa_xxx(ctx)` e pô-la em `ETAPAS_POR_ARQUIVO` ou `ETAPAS_FINAIS` |
| Retirar uma etapa de vez | `src/pipeline.py` | Apagar a linha dela em `ETAPAS_POR_ARQUIVO` / `ETAPAS_FINAIS` |
| Título e nome da empresa no painel | `config/configuracoes.py` | `DASHBOARD` |
| Impedir o cliente de importar ficheiros | `config/configuracoes.py` | `DASHBOARD["importar_no_modo_consulta"] = False` |
| Cores do painel | `src/etapa_11_dashboard/template.html` | Bloco `:root` no início (`--brand`, `--accent`). As cores das áreas estão em `CORES_FIXAS` no `dashboard.py` |
| Textos do painel (frases, avisos) | `src/etapa_11_dashboard/template.html` | ⌘/Ctrl+F pelo texto que vê no ecrã |
| Um número novo no painel | `dashboard.py` → `coletar_dados()` **e** `template.html` → `renderKPIs()` | Calcular em Python, mostrar em JavaScript |
| Um comando novo (`python main.py xyz`) | `main.py` | `sub.add_parser("xyz")` e um `elif comando == "xyz"` |
| Modelo ou esforço da IA | `config/configuracoes.py` | `IA` |
| Guardar a base na nuvem (Turso) | ficheiro `.env` | `TURSO_DATABASE_URL` e `TURSO_AUTH_TOKEN` (ver README → "Base de dados na nuvem") |
| De quanto em quanto tempo envia para a nuvem | `config/configuracoes.py` | `NUVEM["enviar_a_cada_segundos"]` |
| Trocar SQLite/Turso por outro banco | `src/comum/banco.py` | `conexao()` (o resto do sistema só usa esta função) |

**Depois de mudar algo:** corra **⑥ Testes** e confirme que fica tudo verde ✔.

---

## 7. Base de dados

| Tabela | Criada por | Conteúdo |
|---|---|---|
| `controle_importacao` | Etapa 2 | Um registo por ficheiro recebido: estado, hash, linhas lidas e gravadas |
| `historico` | Etapa 9 | Tudo o que aconteceu, incluindo cada edição manual com o valor antes e depois |
| `dados_<área>` (ex.: `dados_vendas`, `dados_dispositivos_tecnologicos`) | Etapa 7 | Os dados tratados, uma tabela por área |
| `areas` | Etapa 6 | As áreas criadas a partir dos ficheiros (nome bonito, data, origem) |

Para ver as tabelas no VS Code, clique em `banco/sistema.db` (com a extensão SQLite Viewer). Também as pode ver no painel → **Base de dados**.

---

## 8. Convenções do código

- **Português** em nomes, comentários e mensagens, para ser fácil de seguir.
- **Uma pasta por etapa**, com o número do fluxograma no nome (`etapa_05_…`).
- **Funções pequenas** com um comentário no topo a dizer o que fazem.
- **Funções começadas por `_`** (ex.: `_preparar`) são internas ao ficheiro. As outras são para usar de fora.
- **Nada de valores "escondidos" no código.** O que pode mudar está em `config/configuracoes.py`.
- **Tudo fica registado.** Use `logger.info("…")` para mostrar no ecrã e `historico.registrar(...)` para a auditoria.
