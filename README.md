# Campinas em Movimento

Projeto de Bancos de Dados Nao Relacionais - PUC-Campinas.
**Integrantes:** Henry Demetrio, Cauã Ricci Meneguetti, Rodrigo Andrino, Filipe Asaph.

## COMECE AQUI - reproduzir em outra maquina (Windows/PowerShell)

**Nao use a conta Atlas do grupo.** Crie seu proprio cluster MongoDB Atlas, usuario de banco e regra de Network Access para o IP da sua maquina. Anote a URI de conexao. O repositório nao tem credenciais reais.

```powershell
git clone https://github.com/HenryDemetrio/Campinas-em-Movimento.git
cd Campinas-em-Movimento
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r frontend\requirements.txt python-dotenv
Copy-Item .env.atlas.example .env.atlas
```

Abra `.env.atlas` e configure **as credenciais de SUA propria conta**:

```dotenv
MONGO_URI='mongodb+srv://SEU_USUARIO:SUA_SENHA@SEU_CLUSTER.mongodb.net/?retryWrites=true&w=majority'
MONGO_DB=campinas_em_movimento
```

### Popular o MongoDB a partir de DADOS REAIS (seed)

```powershell
.\.venv\Scripts\python.exe -m scripts.seed --dry-run
.\.venv\Scripts\python.exe -m scripts.seed
```

O comando valida SHA-256 dos snapshots, cria `sinistros`, `veiculos`, `pessoas`, `frota` e seus indices e importa, respectivamente, **2.590, 4.524, 5.407 e 21 registros reais**. Somente rode em um banco NOVO: o script nao sobrescreve dados existentes sem `--force`.

### Rodar FastAPI e dashboard

Terminal 1 (deixe aberto):

```powershell
.\.venv\Scripts\python.exe -c "from dotenv import load_dotenv; load_dotenv('.env.atlas', override=True); import uvicorn; uvicorn.run('backend.main:app',host='127.0.0.1',port=8000)"
```

Terminal 2 (deixe aberto):

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend\app.py
```

Acesse **http://localhost:8000/docs** (API) e **http://localhost:8501** (dashboard).

Terminal 3 (teste com a API funcionando):

```powershell
.\.venv\Scripts\python.exe -m scripts.conferir_api
```

### Prova: dashboard NAO le CSV

Depois do seed, pare os terminais 1 e 2 (`Ctrl+C`), renomeie a pasta dos dados e REINICIE a API e o Streamlit com os mesmos comandos acima:

```powershell
Rename-Item .\dados dados_ocultados
```

Os graficos devem continuar aparecendo. Em outro terminal, rode `python -m scripts.conferir_api` para confirmar que ha zero CSVs em `dados/` e que a API le os documentos do MongoDB. Ao terminar:

```powershell
Rename-Item .\dados_ocultados dados
```

**Nao execute ETL, importar CSV ou seed enquanto a pasta estiver renomeada.** O seed e a importacao acontecem ANTES, em etapas separadas.

## Onde estao os arquivos reais e como refazer o tratamento

- `dados/*.csv`: cinco CSVs de entrada **reais, ja recortados** do Infosiga para Campinas/2025 e Senatran para Campinas/setembro de 2026. Incluem os registros que o ETL exclui. **Nao sao o ZIP historico integral de Sao Paulo.**
- `dados/tratados/*.csv`: quatro arquivos de saida gerados de verdade pelo ETL, para verificacao manual.
- `dados/seed/*.jsonl.gz` e `manifesto.json`: registros tratados em formato proprio para a carga, com checksums e quantidades.
- `tests/amostra_artificial/*.csv`: somente para testes; NUNCA usar como dados reais.

Para executar novamente o ETL **a partir dos CSVs da pasta `dados/`**, sem alterar o banco:

```powershell
.\.venv\Scripts\python.exe -m scripts.validar_bases
.\.venv\Scripts\python.exe -m pytest -q tests\test_etl.py
```

Para gravar os resultados do ETL em seu proprio Atlas (em vez do seed), use:

```powershell
.\.venv\Scripts\python.exe -c "from dotenv import load_dotenv; load_dotenv('.env.atlas', override=True); from backend.import_data import import_all; import_all('dados')"
```

**Cuidado:** esse comando substitui as colecoes do banco indicado no `.env.atlas`! Prefira `scripts.seed` para criacao inicial.

### Fluxo e fontes

`CSV de entrada (Infosiga/Senatran) -> backend/etl.py -> backend/import_data.py OU scripts/seed.py -> MongoDB Atlas -> backend/main.py (FastAPI) -> frontend/app.py (Streamlit)`

- Infosiga/Detran-SP: sinistros, veiculos e pessoas registradas em Campinas no ano de 2025.
- Senatran/Ministerio dos Transportes: composicao da frota de Campinas em setembro de 2026, **sem calcular taxas de sinistros entre anos distintos**.
- O ETL descarta 2.464 registros classificados como notificacao na entrada dos sinistros; 5.054 -> 2.590.
- Os graficos 01 a 07 e o grafo usam dados do Infosiga; o grafico 08 usa dados da Senatran.

### Seguranca e GitHub

O arquivo `.env.atlas` nunca deve ser commitado. Se foi publicado anteriormente, revogue/rotacione a senha e remova credenciais tambem do historico do Git. O `.env.atlas.example` usa apenas placeholders. O professor pode usar seu proprio MongoDB sem acesso a conta do grupo.

---

## Documentacao complementar

A explicacao tecnica mais extensa esta em `Entrega/Relatorio do projeto.docx`, e os comentarios no codigo documentam cada etapa.


## Evidência do painel

A pasta `evidencias/` contém uma captura do dashboard em execução em 03/12/2026. A imagem registra os indicadores carregados no painel e os gráficos de sinistros de 2025.
