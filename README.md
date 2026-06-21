# Pipeline de Modernizacao SQL para Python

Pipeline hibrida para modernizacao de stored procedures PL/pgSQL para Python 3.14.

## Fluxo da pipeline

```text
POST /modernize
    |
    v
parsing
    |
    v
semantic_analysis
    |
    v
generation
    |
    v
validation
    |
    v
modernization_history
```

## Etapas

### Parsing

Recebe o codigo PL/pgSQL e extrai uma representacao estruturada com tipo do objeto, nome, parametros, retorno, variaveis declaradas e comandos relevantes.

### Analise semantica

Identifica construcoes relevantes para traducao, como `RAISE`, `EXCEPTION`, `GET DIAGNOSTICS`, `FOR UPDATE`, `CURSOR`, `RETURN QUERY`, `WITH RECURSIVE` e `jsonb_build_object`.

### Geracao

Gera codigo Python 3.14 a partir do resultado do parsing e da analise semantica.

### Validacao

Valida o codigo Python gerado com `ast.parse`.

## Decisoes tecnicas

- A pipeline e orquestrada com LangGraph.
- O estado compartilhado do grafo e tipado com `TypedDict`.
- A API HTTP foi implementada com FastAPI.
- A persistencia usa PostgreSQL e `psycopg`.
- O campo `report` usa `JSONB`.
- As consultas SQL principais foram mantidas como SQL parametrizado.
- Regras simples de validacao foram traduzidas para Python.
- Parametros `OUT` foram representados como `dict`.
- Retornos tabulares foram representados como `list[dict]`.
- As funcoes geradas assumem que a transacao e controlada pela camada chamadora ou pelo contexto da conexao recebida.

## Trade-offs

- A solucao nao implementa um tradutor completo de PL/pgSQL.
- A geracao usa templates controlados para os anexos B a F.
- CTE recursiva e consultas transacionais foram mantidas em SQL para preservar semantica.
- No Anexo D, os comandos `FOR UPDATE` foram preservados, mas `commit` e `rollback` ficam sob responsabilidade da camada que fornece a conexao. Em uma evolucao, as funcoes geradas poderiam receber um gerenciador transacional explicito.
- O cursor do Anexo E foi traduzido para loop em Python como decisao de MVP, preservando a semantica da procedure original e mantendo a implementacao dentro do escopo. Essa abordagem pode gerar consultas repetidas para buscar a taxa vigente por transacao. Em uma evolucao, esse ponto deve ser otimizado com processamento em lote, pre-carregamento das taxas vigentes ou reescrita set-based no SQL.

## Estrutura

```text
src/modernizer/
  api.py
  graph.py
  state.py
  schemas.py
  settings.py
  nodes/
    parsing.py
    semantic_analysis.py
    generation.py
    validation.py
  persistence/
    database.py
    repository.py
examples/
  schema.sql
  procedures/
sql/
  001_create_modernization_history.sql
outputs/
tests/
```

## Variaveis de ambiente

Crie um arquivo `.env` com base em `.env.example`.

```text
DATABASE_URL=postgresql://modernizer:modernizer@localhost:5432/modernizer
APP_ENV=local
```

## Execucao local

Instale as dependencias:

```powershell
python -m pip install -r requirements.txt
```

Suba o PostgreSQL:

```powershell
docker compose up -d postgres
```

Na primeira criacao do volume do PostgreSQL, o Docker Compose executa automaticamente:

```text
sql/001_create_modernization_history.sql
```

Esse script cria a tabela `modernization_history`.

Verifique o banco:

```powershell
docker compose ps
docker compose exec -T postgres psql -U modernizer -d modernizer -c "\dt"
```

Para aplicar o script manualmente em um banco ja existente:

```powershell
docker compose exec -T postgres psql -U modernizer -d modernizer -f /docker-entrypoint-initdb.d/001_create_modernization_history.sql
```

Execute a API:

```powershell
$env:PYTHONPATH="src"
python -m uvicorn modernizer.api:app --reload
```

Verifique a saude:

```powershell
curl http://localhost:8000/health
```

## Endpoint POST /modernize

```http
POST /modernize
Content-Type: application/json
```

Exemplo de corpo:

```json
{
  "source_code": "CREATE OR REPLACE FUNCTION ...",
  "schema_context": "CREATE TABLE ..."
}
```

Resposta:

```json
{
  "status": "success",
  "generated_code": "...",
  "report": {
    "parsing": {},
    "semantic_analysis": {},
    "generation": {},
    "validation": {},
    "persistence": {}
  },
  "errors": []
}
```

## Resultados dos anexos

Os resultados das execucoes dos anexos B a F estao em:

```text
outputs/anexo_b/
outputs/anexo_c/
outputs/anexo_d/
outputs/anexo_e/
outputs/anexo_f/
```

Cada pasta contem:

```text
generated.py
report.json
```

## Testes

Execute:

```powershell
$env:PYTHONPATH="src"
python -m pytest
```

Verificacao estatica:

```powershell
python -m ruff check .
```

## Limitacoes conhecidas

- A cobertura sintatica de PL/pgSQL e limitada aos anexos do desafio.
- A geracao de codigo e baseada em templates.
- Nao ha comparacao comportamental automatica contra stored procedures executadas no banco legado.
- Nao ha observabilidade com Langfuse ou LangSmith.
- Nao ha metricas persistidas de avaliacao da qualidade da migracao.

## Evolucoes possiveis

- Adicionar parser SQL mais robusto.
- Adicionar metricas automaticas de avaliacao.
- Adicionar comparacao comportamental contra banco de teste.
- Adicionar observabilidade com Langfuse.
- Otimizar o processamento do Anexo E para reduzir consultas repetidas no loop.
- Expandir a geracao para outros dialetos SQL.
