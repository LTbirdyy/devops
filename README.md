# Encurtador de URLs
[![CI](https://github.com/LTbirdyy/devops/actions/workflows/ci.yml/badge.svg)](https://github.com/LTbirdyy/devops/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![Status](https://img.shields.io/badge/Status-Entrega%20final%20(A3)-green)

Projeto da disciplina de Integração DevOps — Ciência da Computação 2026_2.

Encurta URLs longas em códigos curtos, com cache em Redis para acelerar os
redirecionamentos mais acessados e persistência em PostgreSQL. O projeto cobre
o ciclo completo: integração contínua, entrega contínua, segurança automatizada
(DevSecOps) e observabilidade.

## Sumário

1. [Arquitetura da solução](#arquitetura-da-solução)
2. [Stack](#stack)
3. [Estratégia de ramificação e papéis do grupo](#estratégia-de-ramificação-e-workflow-do-time)
4. [Estrutura do projeto](#estrutura-do-projeto)
5. [Como rodar localmente](#como-rodar-localmente)
6. [Pipeline de CI/CD](#pipeline-de-cicd)
7. [DevSecOps](#devsecops)
8. [Observabilidade e telemetria](#observabilidade-e-telemetria)
9. [Gestão de configurações e segredos](#gestão-de-configurações-e-segredos)
10. [Versionamento e rollback](#versionamento-e-rollback)
11. [Análise de riscos](#análise-de-riscos)
12. [Post-mortem simplificado](#post-mortem-simplificado)
13. [Problemas comuns](#problemas-comuns)

## Arquitetura da solução

```mermaid
flowchart LR
    U[Usuário / navegador] -->|HTTP :8000| A[Aplicação FastAPI]
    A -->|SQL| P[(PostgreSQL)]
    A -->|cache| R[(Redis)]
    A -->|/metrics| PR[Prometheus]
    PR --> G[Grafana :3000]
    A -.->|logs JSON no stdout| AL[Alloy]
    AL --> L[Loki]
    L --> G
```

| Componente | Função |
|---|---|
| **Aplicação (FastAPI)** | API REST, redirecionamento e página web. Expõe `/health` e `/metrics`, e escreve logs em JSON. |
| **PostgreSQL** | Guarda os links (tabela `urls`). Os dados ficam no volume `pgdata`. |
| **Redis** | Cache de leitura: o redirecionamento consulta o Redis antes do banco (TTL de 1 hora). |
| **Prometheus** | Coleta as métricas da aplicação a cada 5 segundos. |
| **Loki + Alloy** | O Alloy lê os logs dos containers e envia para o Loki. |
| **Grafana** | Dashboard com tráfego, latência, erros, recursos e logs. Provisionado automaticamente. |

**Fluxo de uma requisição:** `POST /shorten` grava no PostgreSQL e já coloca o
link no Redis. `GET /{código}` procura primeiro no Redis; se não achar, busca no
PostgreSQL, repovoa o cache e redireciona (HTTP 307).

## Stack

- **Backend:** FastAPI (Python)
- **Banco de dados:** PostgreSQL (via SQLAlchemy) e Redis (cache)
- **Front-end:** HTML/CSS/JS simples, servido pelo próprio FastAPI
- **Testes:** pytest
- **Contêineres:** Docker e Docker Compose
- **CI/CD:** GitHub Actions, com imagens no GitHub Container Registry (GHCR)
- **DevSecOps:** Bandit (SAST), pip-audit (dependências) e Trivy (segredos, Dockerfile e imagem)
- **Observabilidade:** Prometheus, Grafana, Loki e Grafana Alloy

## Estratégia de ramificação e workflow do time

Usamos **Trunk-Based Development**:

- A branch `main` é a única branch de longa duração e representa sempre o
  estado estável do projeto.
- Toda alteração é feita em uma branch curta a partir da `main`, nomeada por
  tipo de tarefa: `feature/nome-da-tarefa`, `fix/nome-do-bug`,
  `docs/nome-do-ajuste` ou `feature/nome-do-responsavel`.
- A `main` é protegida: não é possível dar push direto nela. Toda mudança
  entra via **Pull Request**, que exige:
  - Aprovação de pelo menos 1 outro membro do grupo
  - O pipeline de CI (`build-and-test`) passando
- Versões são marcadas com **tags** (`v1.0.0`) criadas a partir da `main`;
  é a tag que dispara o pipeline de entrega (CD).
- Mensagens de commit seguem o padrão [Conventional Commits](https://www.conventionalcommits.org/)
  (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).

### Papéis do grupo

| Membro           | Papel | Responsabilidades |
|------------------|---|---|
| Gabriel Fernando | Desenvolvedor | Backend: API, persistência, cache, testes automatizados |
| Alex Xiwang      | Qualidade | Front-end e validação do fluxo de uso ponta a ponta |
| Daniel Godoi     | Operações/Infraestrutura | Git, CI/CD, documentação técnica |

## Estrutura do projeto

```
devops/
├── app/
│   ├── main.py            # rotas, middleware de métricas/logs e /metrics
│   ├── metrics.py         # definição das métricas Prometheus
│   ├── logging_config.py  # logs estruturados em JSON
│   ├── models.py          # tabela de URLs (SQLAlchemy)
│   ├── schemas.py         # validação de entrada/saída (Pydantic)
│   ├── shortener.py       # geração do código curto
│   ├── cache.py           # integração com Redis
│   ├── config.py          # configurações via variáveis de ambiente
│   └── static/index.html  # front-end
├── tests/                 # testes automatizados (pytest)
├── observability/
│   ├── prometheus/        # configuração de coleta
│   ├── grafana/           # datasources e dashboard (provisionados)
│   └── alloy/             # coleta de logs
├── scripts/
│   ├── generate_traffic.py       # gera tráfego para o dashboard
│   ├── observability_check.py    # verificação usada pelo CI/CD
│   └── deploy-local.ps1          # deploy local de uma versão do GHCR
├── docs/
│   ├── ROLLBACK.md        # versionamento e simulação de rollback
│   └── ROTEIRO_DEMO.md    # roteiro da apresentação ao vivo
├── .github/workflows/
│   ├── ci.yml             # integração contínua e DevSecOps
│   └── cd.yml             # entrega contínua (publicação + deploy)
├── Dockerfile             # imagem da aplicação
├── docker-compose.yml     # app + Postgres + Redis + observabilidade
├── .env.example           # modelo das variáveis de ambiente
└── requirements.txt
```

## Como rodar localmente

Primeiro, clone o repositório:

```bash
git clone https://github.com/LTbirdyy/devops.git
cd devops
```

### Opção 1: stack completa com Docker (recomendada)

Pré-requisito: Docker Desktop instalado e aberto. É o mesmo ambiente do pipeline
de CD: aplicação, PostgreSQL, Redis, Prometheus, Grafana, Loki e Alloy.

**Windows (PowerShell):**
```powershell
copy .env.example .env
notepad .env          # troque POSTGRES_PASSWORD e GRAFANA_ADMIN_PASSWORD
docker compose up --build
```

**Mac/Linux:**
```bash
cp .env.example .env
nano .env             # troque POSTGRES_PASSWORD e GRAFANA_ADMIN_PASSWORD
docker compose up --build
```

> Use apenas letras e números nas senhas: caracteres como `@`, `/`, `:` e `#`
> quebram a URL de conexão do banco.

| Serviço | Endereço |
|---|---|
| Aplicação | http://localhost:8000 |
| Grafana | http://localhost:3000 (usuário `admin`, senha = `GRAFANA_ADMIN_PASSWORD`) |
| Prometheus | http://localhost:9090 |

No Grafana, abra **Dashboards → Encurtador de URLs - Observabilidade**. Para
ver os gráficos se mexendo, gere tráfego em outro terminal:

```bash
python scripts/generate_traffic.py --url http://localhost:8000 --duration 60 --rps 5
```

Para conferir: `docker compose ps` deve mostrar os serviços rodando, e
`http://localhost:8000/health` deve responder `{"status":"ok"}`.

Para parar: `Ctrl+C` e depois `docker compose down`. Use `docker compose down -v`
para apagar também os dados (necessário se você trocar a senha do banco depois
dele já ter sido criado).

### Opção 2: sem Docker (modo de desenvolvimento)

Usa um arquivo SQLite local no lugar do Postgres e um Redis "falso" em memória
(`fakeredis`, o mesmo dos testes). Não inclui Prometheus nem Grafana, mas o
endpoint `/metrics` continua funcionando. Requer Python 3.11 ou superior.

**1. Crie e ative o ambiente virtual**

*Windows (PowerShell):*
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```
> Se aparecer um erro dizendo que a execução de scripts está desabilitada, rode uma vez:
> `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, depois tente ativar de novo.

*Mac/Linux:*
```bash
python3 -m venv venv
source venv/bin/activate
```

Se estiver usando o PyCharm, ele pode já ter criado e ativado uma pasta
`.venv` automaticamente. Nesse caso não é necessário criar outra.

**2. Instale as dependências**

```bash
pip install -r requirements.txt
```

**3. Rode a aplicação**

*Windows (PowerShell):*
```powershell
$env:TESTING='true'
uvicorn app.main:app --reload
```

*Mac/Linux:*
```bash
TESTING=true uvicorn app.main:app --reload
```

Acesse **http://localhost:8000**.

> **Por que `TESTING=true`?** Sem ele a aplicação tenta conectar num Redis de
> verdade em `localhost:6379` e, se ele não existir, quebra com
> `redis.exceptions.ConnectionError`. A variável só vale para o terminal em que
> foi definida: se você abrir uma janela nova, defina de novo.

### Como rodar os testes automatizados

**Windows (PowerShell):**
```powershell
$env:TESTING='true'; python -m pytest -v
```

**Mac/Linux:**
```bash
TESTING=true python -m pytest -v
```
(Usar `python -m pytest` em vez de só `pytest` evita erros de importação do
módulo `app` em algumas configurações.)

### Endpoints da API

| Método | Rota            | Descrição                                                |
|--------|-----------------|-----------------------------------------------------------|
| GET    | `/`             | Página do front-end                                        |
| POST   | `/shorten`      | Recebe `{"url": "https://..."}` e retorna o código curto  |
| GET    | `/{short_code}` | Redireciona para a URL original                            |
| GET    | `/health`       | Healthcheck (usado pelo Docker, pelo CI e pelo CD)         |
| GET    | `/metrics`      | Métricas no formato Prometheus                             |

## Pipeline de CI/CD

```mermaid
flowchart LR
    C[Commit / Pull Request] --> T[Testes]
    C --> S[SAST: Bandit]
    C --> D[Dependências: pip-audit]
    C --> I[Trivy: segredos, Dockerfile e imagem]
    C --> K[Compose + verificação de métricas]
    T --> M{Merge na main}
    S --> M
    D --> M
    I --> M
    K --> M
    M --> V[Tag vX.Y.Z]
    V --> G[Gate Trivy na imagem]
    G --> B[Build e push no GHCR]
    B --> R[Release no GitHub]
    B --> H[Deploy em homologação + smoke test + métricas]
    H -- falhou --> RB[Rollback: reexecutar o cd com a versão anterior]
```

| Workflow → job | Quando roda | O que faz |
|---|---|---|
| `ci.yml` → `test` | Push e PR na `main` | Roda os testes (`pytest`) |
| `ci.yml` → `docker-build` | Push e PR na `main` | Valida que o Dockerfile gera a imagem |
| `ci.yml` → `sast-bandit` | Push e PR na `main` | **SAST:** análise estática do código Python |
| `ci.yml` → `dependency-scan` | Push e PR na `main` | **pip-audit:** vulnerabilidades nas dependências |
| `ci.yml` → `container-scan` | Push e PR na `main` | **Trivy:** segredos, Dockerfile e vulnerabilidades na imagem |
| `ci.yml` → `compose-smoke-test` | Push e PR na `main` | Sobe a stack completa, testa a aplicação e confere métricas e dashboard |
| `cd.yml` → `build-and-push` | Ao criar uma tag `vX.Y.Z` | Gate de segurança, build, push no GHCR com tags semânticas e Release |
| `cd.yml` → `deploy-homologacao` | Após o build, ou manualmente (rollback) | Baixa a imagem versionada, sobe o ambiente, roda smoke test e verifica métricas |

O ambiente de homologação é **simulado**: roda na máquina temporária do GitHub
Actions, não em um servidor persistente. Para ver o Grafana com a versão
implantada, o script `scripts/deploy-local.ps1` repete o deploy na máquina local
a partir da mesma imagem publicada no GHCR.

## DevSecOps

Todas as etapas abaixo rodam automaticamente a cada PR e push, e **reprovam o
pipeline** se encontrarem problema.

| Camada | Ferramenta | O que verifica |
|---|---|---|
| Código (SAST) | Bandit | Padrões inseguros no código Python (senha fixa, `eval`, aleatoriedade fraca etc.) |
| Dependências | pip-audit | CVEs conhecidos nos pacotes, inclusive os transitivos |
| Repositório | Trivy (`fs`) | Segredos commitados e más configurações do Dockerfile |
| Contêiner | Trivy (`image`) | Vulnerabilidades HIGH/CRITICAL com correção disponível na imagem final |
| Publicação | Trivy no `cd.yml` | Impede que uma imagem vulnerável seja publicada no registry |

**Achados reais corrigidos durante o projeto:**

- **SAST (Bandit B311):** o código curto era gerado com `random`, previsível.
  Passou a usar `secrets`, o que dificulta enumerar links de outras pessoas.
- **Dependências (pip-audit):** o scan inicial encontrou 18 ocorrências (9
  avisos distintos) em 3 pacotes: `starlette` (puxado pelo FastAPI 0.115.0),
  `pytest` e `python-dotenv`. Foram atualizados `fastapi` (0.115.0 para 0.165.2,
  que traz um `starlette` corrigido) e `pytest` (8.3.3 para 9.2.0). O
  `python-dotenv` nem era usado e foi removido das dependências diretas. Depois
  disso o pip-audit reporta zero vulnerabilidades.
- **Cadeia de suprimentos do próprio scanner:** em março de 2026, as tags da
  ação `aquasecurity/trivy-action` e as imagens do Trivy a partir da 0.69.4
  foram comprometidas num ataque. Por isso o pipeline **não usa a ação**: roda a
  imagem `aquasec/trivy:0.69.3`, com versão fixa, que o aviso oficial
  (GHSA-69fq-xp46-6x23) indica como não afetada. Todas as ferramentas do
  pipeline têm versão fixada.

## Observabilidade e telemetria

A aplicação é instrumentada em `app/main.py` (middleware) e `app/metrics.py`.

**Métricas** (expostas em `/metrics`, coletadas pelo Prometheus):

| Métrica | Tipo | Uso no dashboard |
|---|---|---|
| `http_requests_total{method,path,status}` | Counter | Tráfego e taxa de erros |
| `http_request_duration_seconds` | Histogram | Latência (p50, p95, p99) |
| `http_requests_in_progress` | Gauge | Requisições em andamento |
| `urls_shortened_total` | Counter | URLs encurtadas |
| `redirects_total{source}` | Counter | Redirecionamentos vindos do cache ou do banco |
| `app_info{version}` | Gauge | Versão em execução (muda a cada deploy) |
| `process_cpu_seconds_total`, `process_resident_memory_bytes` | Padrão | Consumo de CPU e memória |

O rótulo `path` usa o padrão da rota (`/{short_code}`) e não o caminho real,
para não criar uma série de métricas nova para cada link encurtado.

**Logs:** cada requisição gera uma linha JSON no stdout
(`timestamp`, `level`, `method`, `path`, `status`, `duration_ms`, `client`). O
Alloy coleta os logs dos containers e envia ao Loki; eles aparecem no painel
"Logs da aplicação" do Grafana.

**Dashboard** (`observability/grafana/dashboards/url-shortener.json`, carregado
automaticamente):

| Indicador pedido | Painéis |
|---|---|
| Tráfego | Tráfego (req/s), Tráfego por rota, Redirecionamentos por origem |
| Latência | Latência p95 e série com p50, p95 e p99 |
| Taxa de erros | Taxa de erros (4xx e 5xx), Erros por status |
| Consumo de recursos | CPU, Memória e Requisições em andamento |
| Deploy | Versão em execução |
| Logs | Logs da aplicação (Loki) |

O script `scripts/observability_check.py` é executado pelo CI e pelo CD: gera
tráfego, consulta o Prometheus e confere se o dashboard foi carregado no
Grafana. Se algo estiver quebrado, o pipeline falha.

## Gestão de configurações e segredos

Nenhuma senha está salva no código-fonte.

| Item | Onde fica | Quem usa |
|---|---|---|
| `GITHUB_TOKEN` | Secret automático, gerado pelo GitHub a cada execução | `cd.yml` (login no GHCR e criação da Release) |
| `POSTGRES_PASSWORD` | Secret do Environment `homologacao` | `cd.yml` (deploy) |
| `GRAFANA_ADMIN_PASSWORD` | Secret do Environment `homologacao` | `cd.yml` (deploy) |
| Senhas dos testes do compose | Geradas aleatoriamente a cada execução | `ci.yml` (`compose-smoke-test`) |
| `.env` | Arquivo local de cada pessoa, ignorado pelo Git | `docker compose` na máquina local |
| `.env.example` | Modelo versionado, só com valores de exemplo | Referência para criar o `.env` |

O `docker-compose.yml` exige `POSTGRES_PASSWORD` e `GRAFANA_ADMIN_PASSWORD`: se
faltar alguma, o compose se recusa a subir, em vez de usar uma senha padrão.

## Versionamento e rollback

Usamos versionamento semântico (`MAJOR.MINOR.PATCH`). Cada versão é uma tag
Git, e o `cd.yml` publica as tags de imagem `1.0.0`, `1.0` e `latest` no GHCR.

Para lançar uma versão (com a `main` atualizada e o CI verde):

```bash
git checkout main
git pull
git tag v1.1.0
git push origin v1.1.0
```

Para fazer **rollback**: *Actions → cd → Run workflow* e informar a última
versão estável (ex.: `1.0.1`). O fluxo completo, com as evidências da
simulação, está em [docs/ROLLBACK.md](docs/ROLLBACK.md). A apresentação ao vivo
está roteirizada em [docs/ROTEIRO_DEMO.md](docs/ROTEIRO_DEMO.md).

## Análise de riscos

| # | Risco | Prob. | Impacto | Mitigação | Situação |
|---|---|---|---|---|---|
| 1 | Dependência com vulnerabilidade conhecida | Média | Alto | `pip-audit` e Trivy reprovam o PR; versões fixadas | Mitigado (18 ocorrências encontradas e corrigidas) |
| 2 | Comprometimento de uma ferramenta do pipeline (cadeia de suprimentos) | Baixa | Alto | Versões fixadas, sem ação de terceiros com tag flutuante para o Trivy | Mitigado |
| 3 | Vazamento de segredos | Média | Alto | Secrets do GitHub, `.env` fora do Git, scan de segredos do Trivy, senhas exigidas pelo compose | Mitigado |
| 4 | Código curto previsível (enumeração de links) | Média | Médio | Geração com `secrets` (achado do SAST) | Mitigado |
| 5 | Deploy com defeito chegar ao ambiente | Média | Alto | Smoke test no deploy e rollback por versão (simulado e documentado) | Mitigado |
| 6 | Uso do encurtador para disfarçar links maliciosos (phishing/spam), pois não há autenticação nem limite de requisições | Média | Alto | Não implementado nesta fase. Próximos passos: rate limiting, lista de bloqueio de domínios e autenticação | **Aceito** |
| 7 | Indisponibilidade do PostgreSQL ou do Redis (instância única, sem réplica nem backup) | Média | Alto | Healthchecks, `restart: unless-stopped` e volume persistente. Faltam backup e réplica | **Parcial** |
| 8 | O Alloy monta o `docker.sock`, o que dá visibilidade ampla sobre o Docker | Baixa | Médio | Montagem somente leitura e uso restrito ao ambiente de demonstração. Em produção, usar um coletor sem acesso ao socket | **Aceito** |
| 9 | Contador `access_count` do banco subestima os acessos (respostas do cache não incrementam) | Alta | Baixo | A fonte de verdade para tráfego é a métrica `redirects_total` | Conhecido |
| 10 | Pipeline reprovar por CVE nova publicada de um dia para o outro | Média | Baixo | Rodar o pipeline com antecedência; atualizar o pacote apontado pelo relatório | Conhecido |
## Evidências

### 1. Release `v1.0.0` publicada (`cd` verde)

![cd verde da v1.0.0](docs/evidencias/01-cd-v1.0.0-verde.png)

### 2. Imagens no GitHub Container Registry

![Imagens no GHCR](docs/evidencias/02-ghcr-imagem-1.0.0.png)

### 3. Release `v1.0.0` na página de Releases

![Release v1.0.0](docs/evidencias/03-release-v1.0.0.png)

### 4. Ambiente `homologacao` em Deployments

![Deployments](docs/evidencias/04-deployment-homologacao.png)

### 5. Versão `1.0.2` com falha (deploy vermelho)

![cd vermelho da v1.0.2](docs/evidencias/05-cd-v1.0.2-falha.png)

### 6. Rollback para `1.0.1` (deploy verde)

![Rollback verde](docs/evidencias/06-rollback-verde.png)

### 7. Secret configurado no Environment (valor oculto)

![Secret no Environment](docs/evidencias/07-secrets-environment.png)

## Post-mortem simplificado

### Incidente 1: versão com defeito em homologação (simulado, A2)

- **O que aconteceu:** a versão `1.0.2` foi publicada com uma falha proposital no
  endpoint `/health`. O deploy em homologação ficou vermelho no passo
  "Aguardar a aplicação ficar saudável".
- **Detecção:** automática, pelo smoke test do pipeline, antes de qualquer
  usuário ser afetado.
- **Resposta:** rollback para a `1.0.1` com o workflow `cd` (`workflow_dispatch`),
  sem rebuild. Horários e prints em [docs/ROLLBACK.md](docs/ROLLBACK.md).
- **Causa raiz:** falha injetada de propósito para validar o fluxo.
- **Lições:** o smoke test funciona como porta de entrada; versões nunca são
  reutilizadas; o deploy sempre usa uma versão explícita (nunca `latest`).

### Incidente 2: a falha proposital não falhou (processo, A2)

- **O que aconteceu:** a primeira tentativa de provocar a falha gerou uma tag
  `v1.0.1` num commit **sem** o defeito, e o deploy passou.
- **Detecção:** o resultado verde era o oposto do esperado. A conferência com
  `git show v1.0.1:app/main.py` mostrou o `/health` normal dentro da tag.
- **Causa raiz:** a tag foi criada sem conferir o conteúdo do commit.
- **Ação:** a falha foi refeita na `v1.0.2`, conferindo o conteúdo da tag antes
  do `git push`. A `v1.0.1` ficou como uma versão estável.
- **Lição:** verificar o que uma tag contém antes de enviá-la, pois a tag é o
  gatilho de um deploy.

### Incidente 3: pasta `.idea` commitada por engano (A1)

- **O que aconteceu:** os arquivos de configuração do PyCharm foram para o
  repositório.
- **Ação:** `git rm -r --cached .idea` e `.idea/` adicionado ao `.gitignore`.
- **Lição:** conferir o `git status` antes do commit e manter o `.gitignore`
  completo desde o início.

## Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| `'python' não foi encontrado` | Python não instalado ou não está no PATH | Reinstale o Python marcando "Add Python to PATH", e desative os aliases da Microsoft Store em Configurações → Aplicativos → Aliases de execução de aplicativo |
| `ModuleNotFoundError: No module named 'fastapi'` (ou outro pacote) | Ambiente virtual não ativado, ou dependências não instaladas nele | Confirme que `(venv)` ou `(.venv)` aparece no prompt, depois rode `pip install -r requirements.txt` de novo |
| Erro ao instalar `psycopg2-binary` (`pg_config not found`) | A versão do pacote não tem wheel pronto para a sua versão do Python | Use uma versão mais recente do pacote (`psycopg2-binary==2.9.10` ou superior) |
| `ModuleNotFoundError: No module named 'app'` ao rodar `pytest` | O pytest não está enxergando a pasta raiz do projeto | Rode `python -m pytest -v` em vez de apenas `pytest -v` |
| `PermissionError` ao final dos testes no Windows (arquivo `test_ci.db` em uso) | O Windows trava o arquivo SQLite até a conexão ser fechada | Já corrigido no `tests/conftest.py` com `engine.dispose()` antes de apagar o arquivo |
| `redis.exceptions.ConnectionError` ao rodar o `uvicorn` | Não há Redis rodando em `localhost:6379` | Use `TESTING=true` (Opção 2) ou rode com Docker (Opção 1) |
| `docker` não é reconhecido, ou `cannot connect to the Docker daemon` | Docker Desktop não instalado ou fechado | Abra o Docker Desktop, espere o "Engine running" e abra um terminal novo |
| `defina POSTGRES_PASSWORD no .env` ou `defina GRAFANA_ADMIN_PASSWORD no .env` | O arquivo `.env` não existe, está em outra pasta ou está desatualizado | Rode `copy .env.example .env` na mesma pasta do `docker-compose.yml` e preencha as duas senhas |
| `port is already allocated` (portas 8000, 3000 ou 9090) | Outro processo, como um `uvicorn` antigo, usa a porta | Pare o processo antigo com `Ctrl+C` |
| `password authentication failed` | A senha do `.env` foi trocada depois do banco já ter sido criado | `docker compose down -v` e depois `docker compose up --build` |
| Grafana abre mas os painéis estão vazios | Sem tráfego recente, ou o Prometheus ainda não coletou | Rode `scripts/generate_traffic.py` e ajuste o período do dashboard para "Last 15 minutes" |
| Painel de logs vazio | O Alloy não conseguiu ler o `docker.sock` | Confira com `docker compose logs alloy`; as métricas funcionam sem o painel de logs |

## Roadmap do projeto (A1 → A3)

- [x] A1: Repositório estruturado, código com testes automatizados, pipeline de CI
- [x] A2: Dockerfile, docker-compose, pipeline de CD, gestão de segredos, versionamento/rollback
- [x] A3 (09/12/2026): Pipeline DevSecOps, observabilidade com Grafana, documentação técnica completa e live demo
