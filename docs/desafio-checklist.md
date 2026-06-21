# Checklist do Desafio Tecnico

## Obrigatorio

- [ ] Pipeline com pelo menos 4 etapas
- [ ] Etapa de parsing
- [ ] Etapa de analise semantica
- [ ] Etapa de geracao de codigo Python 3.14
- [ ] Etapa de validacao
- [ ] LangGraph como orquestrador
- [ ] Estado tipado no grafo LangGraph
- [ ] Endpoint `POST /modernize`
- [ ] Endpoint `GET /health`
- [ ] PostgreSQL
- [ ] Tabela `modernization_history`
- [ ] Campo `id`
- [ ] Campo `source_code`
- [ ] Campo `generated_code`
- [ ] Campo `report`
- [ ] Campo `status`
- [ ] Campo `created_at`
- [ ] Persistencia de toda execucao da pipeline
- [ ] README com descricao da pipeline
- [ ] README com fluxo de modernizacao
- [ ] README com instrucoes de execucao local
- [ ] README com decisoes tecnicas
- [ ] README com trade-offs
- [ ] README com limitacoes conhecidas
- [ ] README com desenho do grafo LangGraph
- [ ] Execucao do Anexo B
- [ ] Execucao do Anexo C
- [ ] Execucao do Anexo D
- [ ] Execucao do Anexo E
- [ ] Execucao do Anexo F
- [ ] Resultados da execucao dos anexos B a F

## Bonus

- [ ] Observabilidade com Langfuse ou LangSmith
- [ ] Traces por execucao da pipeline
- [ ] Spans por no do grafo
- [ ] Captura de tela dos traces
- [ ] Testes com `pytest`
- [ ] Checks de qualidade estatica
- [ ] Metrica de avaliacao automatica da pipeline
- [ ] Registro dos resultados da metrica
- [ ] Endpoint ou notebook demonstrando a metrica

## Criterios de avaliacao

- [ ] Funcionamento geral
- [ ] Codigo e estrutura
- [ ] Arquitetura do pipeline
- [ ] Banco de dados
- [ ] Escalabilidade
- [ ] Documentacao
- [ ] Bonus
