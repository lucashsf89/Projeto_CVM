# AI Engineering Guide
## Boas práticas de programação + stack moderna (baixo custo, resiliente e segura)

> Objetivo: servir como guia de desenvolvimento para um software com IA (LLM / RAG / automações inteligentes), com foco em **custo baixo**, **resiliência**, **segurança** e **evolução sustentável**.

---

## 1) Princípios de arquitetura (o que manda no projeto)

### 1.1 Prioridades
1. **Segurança por padrão**
2. **Confiabilidade (resiliência)**
3. **Controle de custo**
4. **Observabilidade**
5. **Velocidade de entrega**
6. **Escalabilidade**

### 1.2 Princípios técnicos
- **Fail-safe**: se a IA falhar, o sistema deve degradar com segurança (fallback, resposta padrão, fila, retry).
- **Stateless na API**: a API principal deve ser stateless sempre que possível.
- **Estado persistente fora da aplicação**: banco, cache, filas e storage separados.
- **Desacoplamento**: separar claramente:
  - API / backend
  - orquestração de IA
  - jobs assíncronos
  - persistência
  - observabilidade
- **Idempotência** em operações críticas (ex.: geração de documentos, chamadas externas, webhooks).
- **Evolução incremental**: comece simples e adicione complexidade só quando houver dor real (evitar “microservicite aguda”).

---

## 2) Stack recomendada (barata + resiliente + segura)

## 2.1 Stack base (recomendada para MVP e crescimento inicial)

### Backend / API
- **Python** (ecossistema forte para IA)
- **FastAPI** para APIs REST/WebSocket
  - bom desempenho
  - tipagem Python
  - validação automática
  - docs automáticas (OpenAPI)  
  FastAPI se posiciona como framework moderno e de alta performance baseado em type hints. :contentReference[oaicite:0]{index=0}

### Validação e contratos
- **Pydantic** (modelos de entrada/saída)
- **OpenAPI** como contrato da API
- **JSON Schema** para payloads críticos

### Banco de dados principal
- **PostgreSQL (gerenciado, se possível)**  
  PostgreSQL mantém versões suportadas com atualizações frequentes e correções de segurança; a documentação oficial indica a versão atual e releases suportados. :contentReference[oaicite:1]{index=1}

### Vetores / RAG
- **pgvector no PostgreSQL** (para reduzir custo e complexidade no início)
  - bom para começar sem adicionar um banco vetorial separado
  - suporta busca vetorial e indexação ANN (ex.: HNSW / IVFFlat)  
  O projeto pgvector documenta busca por similaridade e índices como HNSW e IVFFlat. :contentReference[oaicite:2]{index=2}

> Regra prática: use `Postgres + pgvector` até provar que precisa de um vector DB dedicado.

### Cache / filas leves / rate limiting
- **Redis**
  - cache de respostas
  - rate limiting
  - filas simples
  - sessões temporárias
  - deduplicação de jobs  
  A documentação do Redis destaca uso como cache, banco em memória e até recursos para workloads de IA/vetores. :contentReference[oaicite:3]{index=3}

### Armazenamento de arquivos
- **S3-compatible object storage**
  - prompts versionados
  - uploads
  - logs brutos
  - documentos para RAG
  - artefatos gerados

### Execução / deploy
- **Docker** (padronização de ambiente e deploy)
- **Docker Compose** (dev local e ambientes pequenos)  
  Docker documenta o uso para containerização de aplicações. :contentReference[oaicite:4]{index=4}

### Infra como código
- **Terraform**
  - provisionar infra
  - versionar mudanças
  - reduzir erro manual  
  Terraform é a referência de IaC para criar e versionar infraestrutura de forma reproduzível. :contentReference[oaicite:5]{index=5}

### Observabilidade
- **OpenTelemetry (OTel)** + backend de logs/métricas/traces (ex.: Grafana stack ou serviço gerenciado)
  - traces distribuídos
  - métricas
  - logs correlacionados  
  OpenTelemetry é um framework vendor-neutral para coleta/exportação de traces, métricas e logs, com Collector para pipeline de telemetria. :contentReference[oaicite:6]{index=6}

### CI/CD
- **GitHub Actions**
- pipeline com:
  - lint
  - testes
  - security scan
  - build de imagem
  - deploy por ambiente

---

## 2.2 Stack de IA (prática e econômica)

### Orquestração de IA (recomendação)
- **Comece com código Python + boas abstrações**, sem framework pesado.
- Use um framework de agentes apenas quando houver necessidade real (multi-step, tool orchestration complexa, memory, graphs etc.).

### Padrão recomendado
- **Camada `AI Service` própria** com:
  - `model_router`
  - `prompt_templates`
  - `safety_filters`
  - `tool_executor`
  - `response_parser`
  - `fallback_policies`
  - `cost_tracker`

### Modelos (estratégia de custo)
- **Roteamento por tarefa** (não usar o modelo mais caro pra tudo)
  - classificação / extração → modelo menor
  - geração crítica → modelo maior
  - embeddings → modelo específico
- **Fallback multi-modelo/provedor** para resiliência
- **Timeout por chamada** + retry com backoff
- **Cache semântico / cache por hash** para reduzir custo

### RAG (Retrieval-Augmented Generation)
- Pipeline mínimo:
  1. ingestão de documentos
  2. chunking
  3. embeddings
  4. indexação (pgvector)
  5. retrieval
  6. reranking (opcional)
  7. resposta com citações/fontes internas
- **Sempre separar**:
  - dado bruto
  - dado processado
  - embeddings
  - metadados
  - auditoria de ingestão

---

## 3) Arquitetura de referência (simples e boa)

```text
[Frontend / App]
      |
      v
 [API Gateway / Backend FastAPI]
      |----------------------|
      |                      |
      v                      v
 [AI Service]           [Business Services]
      |                      |
      v                      v
 [Model Provider(s)]   [PostgreSQL + Redis]
      |
      v
 [Tools / Integrations] (ERP, CRM, email, APIs, etc.)

Infra transversal:
- OpenTelemetry (traces, metrics, logs)
- Object Storage (documentos, uploads, artefatos)
- Queue/Workers (jobs assíncronos)
```
