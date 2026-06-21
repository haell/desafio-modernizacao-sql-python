# Checklist do Desafio Tecnico

## Obrigatorio

- [x] Pipeline com pelo menos 4 etapas
- [x] Etapa de parsing
- [x] Etapa de analise semantica
- [x] Etapa de geracao de codigo Python 3.14
- [x] Etapa de validacao
- [x] LangGraph como orquestrador
- [x] Estado tipado no grafo LangGraph
- [x] Endpoint `POST /modernize`
- [x] Endpoint `GET /health`
- [x] PostgreSQL
- [x] Tabela `modernization_history`
- [x] Campo `id`
- [x] Campo `source_code`
- [x] Campo `generated_code`
- [x] Campo `report`
- [x] Campo `status`
- [x] Campo `created_at`
- [x] Persistencia de toda execucao da pipeline
- [x] README com descricao da pipeline
- [x] README com fluxo de modernizacao
- [x] README com instrucoes de execucao local
- [x] README com decisoes tecnicas
- [x] README com trade-offs
- [x] README com limitacoes conhecidas
- [x] README com desenho do grafo LangGraph
- [x] Execucao do Anexo B
- [x] Execucao do Anexo C
- [x] Execucao do Anexo D
- [x] Execucao do Anexo E
- [x] Execucao do Anexo F
- [x] Resultados da execucao dos anexos B a F

## Bonus

- [ ] Observabilidade com Langfuse ou LangSmith
- [ ] Traces por execucao da pipeline
- [ ] Spans por no do grafo
- [ ] Captura de tela dos traces
- [x] Testes com `pytest`
- [x] Checks de qualidade estatica
- [ ] Metrica de avaliacao automatica da pipeline
- [ ] Registro dos resultados da metrica
- [ ] Endpoint ou notebook demonstrando a metrica

## Criterios de avaliacao

- [x] Funcionamento geral
- [x] Codigo e estrutura
- [x] Arquitetura do pipeline
- [x] Banco de dados
- [x] Escalabilidade
- [x] Documentacao
- [ ] Bonus

## Validacao final

- [x] Corrigido `declared_variables` do `report.json` do Anexo E
- [x] Confirmado que todos os `generated.py` passam em `ast.parse`
- [x] Confirmado que `pytest` passa
- [x] Confirmado que `ruff` passa
- [x] Confirmado que o README ensina como criar `modernization_history`
- [x] Confirmado que `outputs/anexo_b` ate `outputs/anexo_f` estao no repositorio
- [x] Confirmado que `.env` real nao foi commitado
- [x] Confirmado que `.env.example` esta commitado
- [x] Confirmado que `docker compose up -d postgres` funciona
- [x] Confirmado que `/health` responde
- [x] Confirmado que `/modernize` salva no banco
