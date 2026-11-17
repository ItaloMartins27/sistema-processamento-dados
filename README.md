# Sistema de Processamento de Arquivos

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2.x-150458?logo=pandas&logoColor=white)
![SQLite](https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite&logoColor=white)
![IA](https://img.shields.io/badge/IA-Claude%20(opcional)-D97757)
![Testes](https://img.shields.io/badge/testes-38%20a%20passar-0ca30c?logo=pytest&logoColor=white)

Sistema em Python que **recebe arquivos, evita duplicados, limpa e classifica os dados, guarda tudo em SQL, exporta para os analistas e gera resumos com Inteligência Artificial**, com um **dashboard** para acompanhar tudo.

Foi construído a seguir o fluxograma do projeto. Cada caixa do fluxograma é uma pasta do código, e o sistema mostra no ecrã qual etapa está a executar.

> **Ver o dashboard:** depois de correr o sistema, abra-o com `python main.py dashboard --abrir`. Há também uma demonstração pronta em [`docs/index.html`](docs/index.html): descarregue o ficheiro e abra-o no navegador.

![Dashboard — tema claro](docs/img/dashboard-claro.png)

> **Vai ler ou alterar o código?** Abra `sistema_processamento.code-workspace` no VS Code e siga o [**Guia do código**](GUIA_DO_CODIGO.md).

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
              áreas criadas a partir dos ficheiros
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

### Sem terminal (para o cliente)

1. Instale o **Python 3** em [python.org](https://www.python.org/downloads/). No Windows, marque **"Add Python to PATH"**.
2. Dê **duplo clique** em:

   | | Cliente (só ver e adicionar ficheiros) | Desenvolvedor (pode editar a base) |
   |---|---|---|
   | **Mac** | `Abrir Painel.command` | `Abrir Painel (Desenvolvedor).command` |
   | **Windows** | `Abrir Painel.bat` | `Abrir Painel (Desenvolvedor).bat` |

3. O painel abre no navegador. **Arraste os ficheiros Excel ou CSV para dentro dele** e o resto é automático.

Na primeira vez o ficheiro prepara tudo sozinho (cria o ambiente e instala as bibliotecas, 1 a 2 minutos). Das outras vezes abre logo. A janela preta tem de ficar aberta enquanto usa o painel.

> No Mac, se aparecer "não é possível abrir porque é de um programador não identificado", clique com o botão direito no ficheiro → **Abrir** → **Abrir**. Só é preciso fazer isto uma vez.

### Pela linha de comando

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
| `python main.py painel` | Abre o painel com servidor local em **modo consulta** (só ver) |
| `python main.py painel --dev` | Abre o painel em **modo desenvolvedor** (pode editar a base) |
| `python main.py tabelas` | Lista as tabelas da base de dados |
| `python main.py ver dados_vendas` | Mostra os registos, com o nº de cada um |
| `python main.py editar dados_vendas 3 cliente="Ana"` | Altera o registo nº 3 |
| `python main.py inserir dados_estoque descricao=Cimento stock_atual=40` | Cria um registo |
| `python main.py apagar dados_outros 2` | Apaga o registo nº 2 (pede confirmação) |
| `python main.py executar "UPDATE …"` | Executa SQL de alteração (pede confirmação) |
| `python main.py desfazer 57` | Anula a edição nº 57 do histórico |
| `python main.py renomear-area teclados "Periféricos"` | Muda o nome de uma área no painel |
| `python main.py recomecar` | Base vazia, por exemplo para tirar os dados de exemplo (guarda uma cópia em `banco/copias/`) |
| `python main.py nuvem` | Mostra se a base está na nuvem e quando foi o último envio |
| `python main.py nuvem --guardar` | Envia já as alterações para a nuvem |
| `python main.py nuvem --enviar-local` | Passa a base deste computador para a nuvem (uma vez) |
| `python main.py recomecar --reimportar` | Base vazia e volta a tratar os ficheiros já processados com as regras atuais |
| `python -m pytest` | Corre os testes automáticos |

## Dashboard

O painel foi pensado para **o cliente final**, incluindo quem não tem costume de mexer com tecnologia. Usa linguagem simples, não tem termos técnicos e a aba **Painel** tem tudo numa só página. É gerado automaticamente no fim de cada `python main.py` em `saida/dashboard/index.html`: um único ficheiro HTML que funciona sem internet.

- **Saudação com resumo:** "Boa tarde! 3 ficheiros foram tratados e 15 registos ficaram organizados…"
- **Números principais clicáveis:** ficheiros recebidos, registos organizados, total em vendas (€), repetidos ignorados e pontos para rever. Cada um leva ao detalhe.
- **Áreas do negócio:** um cartão por área, com ícone, totais e percentagem. Um clique abre os registos dessa área. As áreas **não são fixas**: são criadas a partir dos ficheiros que chegam (ver abaixo).
- **Precisa de atenção:** lista de avisos em linguagem simples (valores fora do normal, registos sem área, ficheiros repetidos ou com erro). Um clique mostra exatamente o que rever.
- **Os seus dados:** escolher a área, pesquisar, filtrar "só valores fora do normal" e **Descarregar para Excel**.
- **Atividade recente e resumo** em frases curtas, escritas pela IA quando está ligada.
- **Adicionar ficheiros a arrastar** (só com o painel aberto por `python main.py painel` ou pelo duplo clique). Arraste um Excel, CSV ou TXT para qualquer sítio da página, ou clique em **Adicionar ficheiros**. Uma janela mostra **cada passo do fluxograma a acontecer** e, no fim, o que aconteceu a cada ficheiro: tratado, repetido ou com erro.
- **Guia rápido "Como usar"** com 4 passos, mostrado na primeira visita.
- **Imprimir / guardar em PDF** e **modo claro/escuro**.
- **Animações suaves:** botões que sobem e brilham ao passar o rato, cartões que se levantam, números que contam até ao valor e barras que crescem. Respeita a opção "reduzir movimento" do sistema.

O título e o nome da empresa mostrados no topo mudam-se em `config/configuracoes.py` → `DASHBOARD`.

Cada área tem sempre a mesma cor. As áreas criadas pelos ficheiros recebem a próxima cor livre pela ordem em que apareceram, e o ícone é escolhido pelo nome da área (ex.: "Dispositivos" → monitor, "Frota" → camião). A paleta foi validada para daltonismo.

### Áreas criadas a partir dos ficheiros

Os nomes das áreas vêm dos próprios ficheiros, não de uma lista fixa:

| Ficheiro inserido | Área no painel |
|---|---|
| `dispositivos_tecnologicos_nov2026.xlsx` | **Dispositivos tecnológicos** (área nova) |
| `teclados e ratos - dezembro.csv` | **Teclados e ratos** (área nova) |
| `dispositivos_dezembro.xlsx` | **Dispositivos tecnológicos** (meses diferentes reutilizam a mesma área) |
| `vendas_novembro.csv` | **Vendas** |
| ficheiro com a coluna `categoria` | a área escrita em cada linha (valores novos criam áreas novas) |
| `relatorio_final.xlsx` (o nome não diz o assunto) | pelo conteúdo; com a IA ligada, ela sugere o nome (ex.: "Periféricos informáticos") |

- Anos, meses e palavras como "relatório", "export" ou "final" são ignorados no nome, e os acentos são repostos ("tecnologicos" → "tecnológicos").
- As áreas em `CATEGORIAS` (config) são só áreas conhecidas, com palavras-chave que ajudam quando o nome do ficheiro não diz nada. Pode deixar `CATEGORIAS = {}` e o sistema cria todas as áreas sozinho.
- Para mudar um nome: `python main.py renomear-area dispositivos_tecnologicos "Periféricos informáticos"`.
- As áreas criadas ficam na tabela `areas`, visível na aba Base de dados.

| Tema escuro | Explorar dados |
|---|---|
| ![Dashboard escuro](docs/img/dashboard-escuro.png) | ![Explorar dados](docs/img/dashboard-explorar.png) |

Há uma versão de demonstração, feita com os dados de exemplo, em [`docs/index.html`](docs/index.html). Basta abri-la no navegador.

**Adicionar ficheiros a arrastar.** Cada passo do fluxograma acende-se à medida que é feito. Um ficheiro repetido é detetado mesmo com outro nome:

![Importar ficheiros a arrastar](docs/img/importar-ficheiros.png)

O cliente também pode importar ficheiros. Para reservar isso ao desenvolvedor, ponha `"importar_no_modo_consulta": False` em `config/configuracoes.py` → `DASHBOARD`.

### Aba "Base de dados": consulta para o cliente, edição para o desenvolvedor

Uma segunda aba mostra **todas as tabelas guardadas**, tal como estão no banco. Pode-se escolher a tabela, pesquisar, ordenar por coluna, mudar de página e descarregar para Excel.

| | Cliente (só consulta) | Desenvolvedor |
|---|---|---|
| Como abrir | o ficheiro `saida/dashboard/index.html` ou `python main.py painel` | `python main.py painel --dev` |
| Ver, pesquisar, ordenar, descarregar | ✔ | ✔ |
| Editar uma célula (duplo clique → Enter) | — | ✔ |
| Criar / apagar registos | — | ✔ |
| Consola SQL | — | ✔ |
| Botão **Desfazer** (no aviso e na Atividade recente) | — | ✔ |
| Adicionar ficheiros a arrastar | ✔ (configurável) | ✔ |
| Nome técnico e tipo de cada coluna | — | ✔ |

| Modo desenvolvedor | Modo consulta (cliente) |
|---|---|
| ![Base de dados — desenvolvedor](docs/img/base-dados-dev.png) | ![Base de dados — consulta](docs/img/base-dados-consulta.png) |

**Três formas de alterar dados (desenvolvedor).** Todas usam as mesmas regras e ficam registadas no histórico, com o valor antes e depois:

1. **No painel:** `python main.py painel --dev`, depois duplo clique numa célula.
2. **Na linha de comando:** `python main.py editar dados_vendas 3 cliente="Ana Silva"` (ver a tabela de comandos acima).
3. **No código Python:**
   ```python
   from src.comum import editor_dados as ed
   ed.ler_tabela("dados_vendas")
   ed.atualizar_registo("dados_vendas", 3, {"cliente": "Ana Silva"})
   ed.inserir_registo("dados_estoque", {"descricao": "Cimento", "stock_atual": 40})
   ed.apagar_registo("dados_outros", 2)
   ed.executar_sql("UPDATE dados_vendas SET valor_total = 0 WHERE id_venda = 9")
   ed.desfazer(57)   # anula a edição nº 57 do histórico
   ```

**Desfazer.** Cada edição guarda o valor anterior no histórico, por isso qualquer alteração, criação ou remoção pode ser anulada:
- no aviso que aparece logo a seguir à edição (botão **Desfazer**);
- na **Atividade recente**, ao lado de cada edição;
- com `python main.py desfazer <nº>`, usando o nº mostrado por `python main.py historico --tipo edicao_manual`.

A anulação também fica registada. Uma edição só pode ser desfeita uma vez, e as alterações feitas com SQL livre não podem ser desfeitas automaticamente.

**Regras de segurança:**
- O controle de importação e o histórico são de **auditoria**: podem ser vistos, nunca alterados.
- Os valores são validados: uma coluna de números não aceita texto, e `1.234,50 €` é convertido sozinho.
- O servidor só aceita ligações **deste computador** (127.0.0.1).
- Qualquer envio (ficheiros ou alterações) exige um código secreto criado em cada arranque, que fica só dentro da página aberta.
- Os ficheiros enviados só são aceites nos formatos permitidos, até 50 MB, e ficam sempre dentro de `dados/entrada/`.
- O ficheiro HTML enviado ao cliente é sempre só de consulta.

## Base de dados na nuvem (Turso)

Com a nuvem ligada, **a base de dados vive na internet**. Se o computador se desligar, avariar ou for trocado, nada se perde: noutro computador, os dados estão lá.

**Como funciona:**
- O sistema trabalha numa cópia local (`banco/nuvem.db`), por isso é rápido e continua a funcionar sem internet.
- Sincroniza sozinho com a nuvem:
  - **ao abrir**, recebe o que mudou noutros computadores;
  - **depois de cada alteração**, envia: no fim de cada processamento, depois de cada edição no painel, de 30 em 30 segundos com o painel aberto e ao fechar.
- No topo do painel aparece o estado ("Guardado na nuvem · 20:10", "A guardar…" ou "Sem ligação…") e um botão **Guardar agora**.

### Ligar (uma vez, cerca de 5 minutos)

1. Crie uma conta gratuita em [turso.tech](https://turso.tech). Pode entrar com a conta do GitHub.
2. Crie uma base de dados (ex.: `sistema-processamento`) numa região perto de si (ex.: Europa).
3. Copie o **URL** da base (começa por `libsql://…turso.io`) e crie uma **chave de acesso (token)**.
   Pela linha de comando do Turso, o mesmo faz-se assim:
   ```bash
   turso db create sistema-processamento
   ```
   ```bash
   turso db show sistema-processamento --url
   ```
   ```bash
   turso db tokens create sistema-processamento
   ```
4. Na pasta do projeto, copie `.env.example` para **`.env`** e cole o URL e a chave.
   O `.env` **nunca vai para o GitHub**: a chave fica só consigo.
5. Confirme com `python main.py nuvem`. Deve dizer *"BASE DE DADOS: NA NUVEM"*.
6. Se já tinha dados neste computador, envie-os uma vez com `python main.py nuvem --enviar-local`. As tabelas que já têm dados na nuvem não são tocadas, para nunca duplicar.

Para voltar a guardar só neste computador, apague ou renomeie o `.env`, ou ponha `NUVEM["ativa"] = False` em `config/configuracoes.py`.

> **Atenção:** os dados ficam nos servidores do Turso. Confirme que isso é permitido para os dados da sua empresa. O plano gratuito tem limites (consulte o site).

## Usar com dados reais (analista de dados)

O sistema automatiza a **preparação dos dados** para análise, a parte repetitiva antes do Excel, Power BI ou Python:
1. receber os ficheiros;
2. limpar;
3. evitar duplicados;
4. organizar;
5. guardar numa base SQL.

**Teste de volume** (portátil, numa cópia do projeto):

| Ficheiros | Resultado |
|---|---|
| CSV de 200 000 linhas + Excel de 50 000 linhas em 2 folhas, com 10 000 linhas repetidas entre eles | Tratados em **14 segundos**, cerca de 670 MB de memória, e as 10 000 repetidas foram ignoradas |
| Descarregar a tabela completa (240 000 linhas) pelo painel | **1,5 segundos** |

**Pensado para dados de empresa:**
- **Excel com várias folhas** ("Janeiro", "Fevereiro"…): lê todas, e a coluna `folha_origem` diz de onde veio cada linha.
- **Um ficheiro, uma área:** um relatório de vendas fica todo em Vendas, mesmo que venda cimento, por isso não se parte o conjunto de dados.
- **A mesma linha em dois relatórios** (ex.: outubro e novembro sobrepostos) é gravada só uma vez. O painel avisa quantas foram ignoradas.
- **Descarregar para Excel traz a tabela completa** (com a pesquisa aplicada) quando o painel é aberto por `Abrir Painel` / `python main.py painel`. O ecrã mostra só as primeiras linhas para ficar rápido. O ficheiro HTML enviado ao cliente contém apenas essas primeiras linhas, e o painel avisa disso.
- **Ligar ao Power BI ou Excel:** a base `banco/sistema.db` é SQLite e liga-se por ODBC. Os TXT em `saida/txt/` abrem diretamente no Excel.

**Limites a conhecer:**
- Uma folha de Excel tem no máximo 1 048 576 linhas. Para mais, use CSV ou vários ficheiros.
- Cada ficheiro é lido de uma vez para a memória: conte com cerca de 3 GB de RAM por cada milhão de linhas.
- Pelo painel, cada ficheiro pode ter até 50 MB (`DASHBOARD["tamanho_maximo_mb"]`). Pela pasta `dados/entrada/` não há limite.
- Duas linhas só contam como iguais se tiverem exatamente os mesmos valores nas mesmas colunas.
- Com a IA ligada, um resumo dos dados e a estrutura das tabelas são enviados ao serviço da Anthropic. Para dados confidenciais, desligue-a com `ETAPAS_ATIVAS["integracao_ia"] = False`.
- O painel abre-se só no computador onde é lançado e não tem utilizadores nem palavras-passe. Com a nuvem ligada, os **dados** ficam acessíveis em qualquer computador que tenha o mesmo `.env`.

## Estrutura de pastas

```
sistema_processamento/
├── Abrir Painel.command / .bat       ← ★ duplo clique para abrir o painel (Mac / Windows)
├── Abrir Painel (Desenvolvedor).*    ← o mesmo, em modo desenvolvedor
├── main.py                           ← ponto de entrada (comandos)
├── requirements.txt                  ← bibliotecas
├── pytest.ini                        ← configuração dos testes
├── GUIA_DO_CODIGO.md                 ← ★ como navegar e alterar o código
├── sistema_processamento.code-workspace ← abrir no VS Code (atalhos, depuração, tarefas)
├── config/
│   └── configuracoes.py              ← ★ tudo o que se pode mudar está aqui
├── src/
│   ├── pipeline.py                   ← liga as etapas pela ordem do fluxograma
│   ├── comum/                        ← partilhado: logger, banco SQL, texto, editor_dados (alterar a base)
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
│   └── etapa_11_dashboard/           ← painel visual (dashboard.py + template.html + servidor.py)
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
├── exemplos/           ← gerador de dados de teste
└── tests/              ← testes automáticos (pytest)
```

## Testes automáticos

Há **38 testes** em [`tests/`](tests/) que verificam o sistema de ponta a ponta. Cada teste corre numa pasta temporária própria, por isso **nunca toca nos dados reais**, e a IA fica desligada (sem custos nem internet).

```bash
pip install pytest
python -m pytest
```

| Ficheiro | O que garante |
|---|---|
| `test_pipeline.py` | O fluxograma completo funciona; um ficheiro repetido é ignorado **mesmo com outro nome**; um ficheiro estragado vai para `erros/` sem parar os outros |
| `test_limpeza.py` | Espaços, linhas vazias e duplicadas, `1.234,50` → 1234.5, datas → AAAA-MM-DD, outliers marcados mas nunca apagados |
| `test_classificacao.py` | Palavras-chave levam à área certa, nenhuma linha se perde e a coluna "categoria" tem prioridade |
| `test_editor_dados.py` | Validação de números, tabelas de auditoria protegidas, SQL perigoso bloqueado e **desfazer** (alterar, criar, apagar) |
| `test_areas.py` | Nomes de áreas tirados dos ficheiros (com acentos, sem meses/anos), meses diferentes na mesma área, funciona sem áreas configuradas, a coluna categoria cria áreas, e renomear |
| `test_nuvem.py` | Sem `.env` fica local; com a nuvem recebe ao abrir e envia no fim; leituras não alteram nada; passar a base local para a nuvem sem duplicar (com uma imitação do Turso, sem internet) |
| `test_dados_reais.py` | Excel com várias folhas lido por inteiro; a mesma linha em dois ficheiros só é gravada uma vez; o download traz a tabela completa (não só o que o painel mostra) |
| `test_servidor.py` | Pedidos sem código secreto ou de outro site são recusados, o modo consulta não altera nada, e arrastar um ficheiro trata-o e mostra as etapas |

## O que cada etapa faz

| Etapa | Descrição |
|---|---|
| 1. Entrada | Procura arquivos novos em `dados/entrada/` e ignora extensões não aceites |
| 2. Controle | Regista cada arquivo no banco com o estado `recebido → processado / duplicado / erro` |
| 3. Duplicidade | Calcula o hash SHA-256 do **conteúdo**: um arquivo renomeado continua a ser detetado como repetido |
| 4. Leitura | Deteta sozinho o separador (`;` `,` tab `\|`) e o encoding. Lê JSON e Excel, **com todas as folhas** (coluna `folha_origem`) |
| 5. Limpeza | Padroniza nomes de colunas, tira espaços, remove linhas vazias e duplicadas, converte `1.234,50 €` → `1234.5`, uniformiza datas e marca outliers (IQR) sem os apagar |
| 6. Classificação | **As áreas são criadas a partir dos ficheiros.** O ficheiro inteiro fica numa área, decidida pela coluna `categoria` (se existir), pelo nome do ficheiro (cria a área se for nova), pelo assunto mais frequente ou pela IA. Com `CLASSIFICAR_POR = "linha"`, cada linha vai para a sua área |
| 7. SQL | Uma tabela por categoria, com `importacao_id` e `arquivo_origem` para rastrear cada linha. Colunas novas são acrescentadas sozinhas. **Linhas que já existem** (vindas de outro ficheiro) não são gravadas duas vezes |
| 8. TXT | Um TXT por categoria (separado por tabulação, abre no Excel) |
| 9. Histórico | Todos os eventos com data/hora para consulta e auditoria |
| 10. IA | Resumos automáticos, perguntas em português e reclassificação das linhas em `outros` |
| 11. Dashboard | Painel HTML com indicadores, gráficos e tabelas, e a aba "Base de dados" (consulta ou edição) |

## Como mudar, retirar ou acrescentar

| Quero… | Onde |
|---|---|
| Desligar uma etapa (ex.: IA, dashboard) | `config/configuracoes.py` → `ETAPAS_ATIVAS` → `False` |
| Retirar uma etapa de vez | `src/pipeline.py` → apagar a linha em `ETAPAS_POR_ARQUIVO` ou `ETAPAS_FINAIS` |
| Acrescentar uma etapa | criar `src/etapa_12_xxx/`, escrever `def etapa_xxx(ctx)` e acrescentá-la à lista em `pipeline.py` |
| Nova área | Não é preciso fazer nada: basta inserir o ficheiro, e a área, a tabela, o TXT e a cor são criados sozinhos |
| Mudar o nome de uma área | `python main.py renomear-area <chave> "Novo nome"` |
| Área conhecida com palavras-chave (ajuda quando o nome do ficheiro não diz nada) | `CATEGORIAS` em `configuracoes.py` |
| Palavras ignoradas nos nomes dos ficheiros | `src/comum/areas.py` → `PALAVRAS_VAZIAS`, `MESES`, `ACENTOS` |
| Mudar palavras-chave | `CATEGORIAS[...]["palavras_chave"]` |
| Classificar cada linha em vez do ficheiro inteiro | `CLASSIFICAR_POR = "linha"` |
| Ler só a 1ª folha dos Excel | `EXCEL_LER_TODAS_AS_FOLHAS = False` |
| Gravar linhas repetidas entre ficheiros | `DUPLICADOS_ENTRE_FICHEIROS = "permitir"` |
| Desligar um passo de limpeza | `LIMPEZA` em `configuracoes.py` |
| Novo passo de limpeza | `src/etapa_05_limpeza/limpeza.py` → nova função + `PASSOS_LIMPEZA` |
| Novo formato de arquivo | `src/etapa_04_leitura/leitor.py` → `LEITORES` + `EXTENSOES_ACEITAS` |
| Trocar SQLite por outro banco | só `src/comum/banco.py` → `conectar()` |
| Mudar cores do dashboard | `src/etapa_11_dashboard/dashboard.py` → `CORES_FIXAS` |
| Novo gráfico no dashboard | dados em `coletar_dados()` + desenho em `template.html` |
| Trocar modelo de IA | `IA["modelo"]` em `configuracoes.py` |
| Regras de edição da base | `src/comum/editor_dados.py` (tabelas protegidas, conversão de valores) |
| Porta do painel | `python main.py painel --porta 8080` |

## Banco de dados

| Tabela | Etapa | Conteúdo |
|---|---|---|
| `controle_importacao` | 2 | um registo por arquivo: hash, estado, linhas lidas/gravadas |
| `historico` | 9 | todos os eventos com data/hora (auditoria) |
| `dados_<área>` (ex.: `dados_vendas`, `dados_dispositivos_tecnologicos`) | 7 | dados tratados, uma tabela por área, com a origem de cada linha |
| `areas` | 6 | áreas criadas pelos ficheiros: nome que aparece no painel, data e origem do nome |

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
