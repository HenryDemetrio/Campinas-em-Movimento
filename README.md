# Campinas em Movimento

**Análise de sinistros de trânsito em Campinas (SP)**  
Projeto de Bancos de Dados Não Relacionais — PUC-Campinas, 2026

**Integrantes:** Henry Demetrio, Cauã Ricci Meneguetti, Rodrigo Andrino e Filipe Asaph.

## Sobre o projeto

O Campinas em Movimento reúne dados públicos sobre sinistros de trânsito e frota de veículos do município de Campinas. O objetivo é organizar essas informações e facilitar sua análise por meio de um painel com indicadores, gráficos e um grafo de relações entre tipos de sinistro e veículos envolvidos.

O sistema foi desenvolvido em Python. Os arquivos de origem passam por tratamento antes de serem importados para o MongoDB Atlas. Uma API construída com FastAPI consulta o banco e fornece os dados utilizados no painel em Streamlit.

O tema se relaciona aos Objetivos de Desenvolvimento Sustentável **ODS 3 — Saúde e Bem-Estar** e **ODS 11 — Cidades e Comunidades Sustentáveis**.

## Dados utilizados

Foram utilizadas duas fontes públicas:

| Fonte | Informações | Período considerado |
|---|---|---|
| Infosiga / Detran-SP | Sinistros de trânsito, veículos envolvidos e pessoas registradas nas ocorrências | 2025 |
| Senatran / Ministério dos Transportes | Frota de Campinas por tipo de veículo | Setembro de 2026 |

Os arquivos originais e os CSVs selecionados estão preservados no Google Drive do grupo. O repositório GitHub contém o código, mas não distribui os CSVs. Para executar o painel com o banco já importado, esses arquivos locais não são necessários. Para repetir a etapa de tratamento e importação, os arquivos a seguir devem ser colocados na pasta `dados/`:

| Arquivo | Conteúdo |
|---|---|
| `infosiga_sinistros_campinas_2025.csv` | Data, horário, tipo e localização dos sinistros, conforme disponibilidade na fonte |
| `infosiga_veiculos_campinas_2025.csv` | Registros de veículos associados aos sinistros |
| `infosiga_pessoas_campinas_2025.csv` | Registros de pessoas associadas aos sinistros |
| `senatran_frota_campinas_setembro_2026.csv` | Frota municipal distribuída pelas categorias originais |
| `senatran_frota_por_tipo_campinas_2026.csv` | Frota reorganizada em linhas de tipo de veículo e quantidade |

A aplicação utiliza os CSVs como entrada para o processamento e a importação. Depois da carga, os indicadores são obtidos do MongoDB, sem leitura direta dos CSVs pelo painel e sem consultas em tempo real aos sites das fontes.

## Organização do projeto

```text
Campinas_em_Movimento_Final_2026/
├── backend/
│   ├── etl.py
│   ├── import_data.py
│   ├── main.py
│   ├── validar_atlas.py
│   └── requirements.txt
├── frontend/
│   ├── app.py
│   └── requirements.txt
├── dados/
├── scripts/
│   ├── validar_bases.py
│   ├── auditoria_real.py
│   └── conferir_api.py
├── tests/
│   └── test_etl.py
├── Entrega/
├── .env.atlas.example
├── .gitignore
├── docker-compose.yml
├── docker-compose.atlas.yml
└── README.md
```

### Arquivos principais

**`backend/etl.py` — Tratamento dos dados**  
Lê os CSVs, padroniza os nomes das colunas, trata campos ausentes e prepara os documentos para o MongoDB. Também aplica as regras de seleção de sinistros e de associação dos registros de veículos e pessoas.

**`backend/import_data.py` — Importação para o MongoDB**  
Executa o tratamento, conecta ao banco pelo PyMongo e grava os dados nas coleções `sinistros`, `veiculos`, `pessoas` e `frota`. Cria os índices utilizados nas consultas e registra as informações da carga. Quando executado novamente, substitui o conteúdo dessas quatro coleções pelos dados processados dos arquivos atuais.

**`backend/main.py` — API**  
Contém os endpoints da FastAPI. Realiza consultas e agregações no MongoDB e devolve as respostas em JSON para o painel. O parâmetro `ano` filtra os dados do Infosiga sem alterar a frota da Senatran.

**`backend/validar_atlas.py` — Validação do banco**  
Testa a conexão com o Atlas, verifica as coleções e os índices e executa uma agregação para conferir os dados armazenados. O script apenas consulta o banco.

**`frontend/app.py` — Painel**  
Consome os endpoints da API e apresenta os indicadores e visualizações com Streamlit, Plotly e NetworkX. O painel solicita novos resultados à API periodicamente, enquanto estiver aberto.

**`scripts/validar_bases.py` — Conferência dos arquivos**  
Executa o tratamento dos CSVs locais e apresenta as quantidades obtidas, sem importar dados para o Atlas.

**`tests/test_etl.py` — Testes do tratamento**  
Reúne testes automatizados das regras aplicadas aos dados de entrada.

**`backend/requirements.txt` e `frontend/requirements.txt`**  
Listam as bibliotecas Python necessárias para executar a API, o processamento e o painel.

**`.env.atlas.example`**  
Modelo das variáveis de conexão com o MongoDB Atlas. A configuração real fica no arquivo local `.env.atlas`, que contém credenciais e não deve ser enviado ao repositório.

**`docker-compose.yml` e `docker-compose.atlas.yml`**  
Oferecem alternativas de execução com Docker. A versão atualmente utilizada também funciona diretamente pelo Python, sem Docker.

**`Entrega/`**  
Contém o material escrito do trabalho. Não interfere na execução da aplicação.

## Tratamento e importação

O processamento é feito em `backend/etl.py`, antes de os registros chegarem ao MongoDB.

Nos **sinistros**, o código verifica o identificador, elimina registros duplicados, mantém o recorte de 2025 e exclui entradas classificadas como notificações. Datas e horários são convertidos para campos úteis às análises, como mês, dia da semana e hora. Coordenadas fora dos limites definidos no código são descartadas.

Nos **veículos** e nas **pessoas**, são mantidos os registros relacionados aos sinistros selecionados. A ligação é feita pelo campo `id_sinistro`. Idades inválidas são tratadas como ausentes e valores textuais não informados recebem uma identificação específica.

Na **frota**, as categorias são organizadas com suas respectivas quantidades. A coluna de total geral não é tratada como uma categoria adicional, evitando dupla contagem.

### Resultado da carga

| Coleção | Registros armazenados |
|---|---:|
| `sinistros` | 2.590 |
| `veiculos` | 4.524 |
| `pessoas` | 5.407 |
| `frota` | 21 |

A seleção inicial continha 5.054 registros de sinistros. Desse conjunto, 2.464 entradas identificadas como notificações foram excluídas, resultando em **2.590 sinistros** na base analisada. A frota de setembro de 2026 soma **1.037.057 veículos** distribuídos em 21 categorias.

## Banco de dados

O banco utilizado no MongoDB Atlas é `campinas_em_movimento`.

As quatro coleções principais separam os dados por assunto:

- **`sinistros`**: data, mês, hora, tipo de sinistro, via e outras informações da ocorrência.
- **`veiculos`**: veículos envolvidos e referência ao sinistro correspondente.
- **`pessoas`**: registros de pessoas associados aos sinistros, com informações como idade e gravidade, quando disponíveis.
- **`frota`**: categorias e quantidades da frota municipal na competência de setembro de 2026.

O importador também mantém a coleção auxiliar **`importacoes`**, com a data e as estatísticas das cargas realizadas.

Foram criados índices para os campos usados nas consultas, entre eles `ano` e `mes`, `hora`, `tipo_sinistro`, `logradouro`, `id_sinistro`, `gravidade` e `competencia`. As consultas da API utilizam recursos de agregação do MongoDB, incluindo agrupamentos, filtros, ordenação e associação entre coleções por `$lookup`.

## API e visualizações

A FastAPI disponibiliza as seguintes rotas:

| Endpoint | Retorno |
|---|---|
| `GET /api/health` | Status da conexão com o MongoDB e contagem de sinistros |
| `GET /api/anos` | Anos disponíveis nos sinistros importados |
| `GET /api/overview` | Totais de sinistros, veículos envolvidos, pessoas registradas e frota |
| `GET /api/charts` | Dados agregados usados nos oito gráficos |
| `GET /api/grafo` | Relações entre tipos de sinistro e tipos de veículos, com quantidade de registros por ligação |
| `GET /api/meta` | Coleções disponíveis e informações da última importação |

O painel apresenta a quantidade de sinistros por mês (com nomes dos meses), por hora do dia, por dia da semana e por tipo. Também mostra registros de pessoas por gravidade, veículos envolvidos por categoria, vias com mais sinistros e a frota por tipo de veículo. Os títulos identificam o período e os gráficos apresentam **contagens, não médias**.

Há um filtro de ano na lateral que se aplica aos indicadores, gráficos do Infosiga e grafo. Atualmente o banco contém apenas sinistros de **2025**, portanto somente esse ano aparece no filtro. Para analisar outros anos, seria necessário preparar e importar novas bases; o ETL distribuído neste projeto foi configurado para o recorte de 2025.

A composição da frota exibe somente categorias com **mais de 5.000 veículos** para facilitar a leitura. Isso não altera a soma total da frota, que continua incluindo todas as categorias da Senatran, com referência em setembro de 2026.

O grafo utiliza as coleções `sinistros` e `veiculos`: cada ligação representa uma combinação de tipo de sinistro e tipo de veículo encontrado nos registros do ano selecionado. A quantidade de registros determina o peso da ligação.

Para filtrar as consultas da API diretamente, também é possível usar `/api/overview?ano=2025`, `/api/charts?ano=2025` e `/api/grafo?ano=2025` no Swagger. As visualizações são carregadas a partir das respostas da API, que consulta o Atlas. Com a página aberta, o painel faz novas consultas a cada **20 segundos**. Esse intervalo atualiza a exibição dos dados armazenados, mas não realiza novas coletas automáticas nos portais oficiais.

## Execução local

A aplicação pode ser executada no Windows, com Python e acesso ao MongoDB Atlas. O banco permanece na nuvem; a API e o painel são iniciados no computador.

### 1. Configuração inicial

Na pasta principal do projeto, crie o arquivo `.env.atlas` com base em `.env.atlas.example` e configure a string de conexão do cluster e o nome do banco:

```dotenv
MONGO_URI='mongodb+srv://USUARIO:SENHA@HOST_DO_CLUSTER/?retryWrites=true&w=majority'
MONGO_DB=campinas_em_movimento
```

A senha do banco deve permanecer apenas no arquivo local. O `.gitignore` impede o envio de `.env.atlas` em commits comuns do Git, desde que o arquivo não tenha sido previamente versionado.

Crie o ambiente virtual e instale as dependências pelo PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r backend\requirements.txt -r frontend\requirements.txt python-dotenv
```

Esses comandos são necessários apenas na configuração inicial do ambiente, ou após alterações nas dependências.

### 2. Iniciar a API

No primeiro terminal, dentro da pasta do projeto:

```powershell
.\.venv\Scripts\python.exe -c "from dotenv import load_dotenv; load_dotenv('.env.atlas'); import uvicorn; uvicorn.run('backend.main:app', host='127.0.0.1', port=8000)"
```

Documentação interativa da API: **http://localhost:8000/docs**

### 3. Iniciar o painel

Em um segundo terminal, mantendo a API em execução:

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend\app.py
```

Painel: **http://localhost:8501**

Os endereços `localhost` são acessíveis apenas no computador em que os serviços estão sendo executados. Para acesso externo, seria necessário publicar a API e o painel em um ambiente de hospedagem.

## Conferência e testes

**Verificação da conexão, coleções, índices e agregações no Atlas:**

```powershell
.\.venv\Scripts\python.exe -c "from dotenv import load_dotenv; load_dotenv('.env.atlas'); from backend.validar_atlas import main; raise SystemExit(main())"
```

**Conferência dos CSVs locais, sem alterações no banco:**

```powershell
.\.venv\Scripts\python.exe -m scripts.validar_bases
```

**Testes automatizados:**

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest -q
```

**Nova importação dos CSVs para o Atlas:**

```powershell
.\.venv\Scripts\python.exe -c "from dotenv import load_dotenv; load_dotenv('.env.atlas'); from backend.import_data import import_all; import_all('dados')"
```

A nova importação substitui os dados das quatro coleções principais. Não é necessária para iniciar o painel quando os dados já estão carregados.

## Funcionamento sem os arquivos CSV

O tratamento em `backend/etl.py` e a importação em `backend/import_data.py` são executados quando é preciso carregar ou atualizar a base do MongoDB. A execução normal da API (`backend/main.py`) consulta apenas as coleções do banco; o painel (`frontend/app.py`) consulta somente a API. Assim, a aplicação continua funcionando sem os CSVs locais, desde que o Atlas esteja acessível e já contenha os dados importados.

Para conferir isso, inicie a FastAPI e o painel normalmente e execute:

```powershell
.\.venv\Scripts\python.exe -m scripts.conferir_api
```

O script consulta as rotas da API e mostra quantos CSVs existem na pasta `dados/`. Para uma demonstração mais completa, renomeie temporariamente a pasta `dados/` para `dados_guardados/`, reinicie a FastAPI e o painel e repita o teste. Depois restaure o nome `dados/`. Nenhum arquivo precisa ser excluído definitivamente.

A validação do tratamento (`python -m scripts.validar_bases`) e a nova importação (`backend.import_data`) **dependem** dos CSVs originais. Elas não fazem parte da execução normal do dashboard.

## Limitações dos dados

Os registros de sinistros e a frota pertencem a períodos diferentes: **2025** e **setembro de 2026**, respectivamente. A aplicação apresenta esses conjuntos separadamente e não calcula taxas de sinistros com base na frota de outro período.

Os gráficos de horário e dia da semana representam a **quantidade acumulada de registros** no período selecionado, não uma média por hora ou por dia. Os números de veículos envolvidos e de pessoas registradas são contagens de linhas das respectivas bases após tratamento. Não correspondem à quantidade de veículos da frota municipal nem, necessariamente, ao total de vítimas. Informações ausentes na fonte não são estimadas pelo sistema.

## Fontes

- [Infosiga — Dados Abertos do Estado de São Paulo](https://dadosabertos.sp.gov.br/dataset/sinistros-infosiga)
- [Senatran — Frota de veículos](https://www.gov.br/transportes/pt-br/assuntos/transito/conteudo-Senatran/frota-de-veiculos-2026)
