# Roteiro da apresentação e demonstração ao vivo (A3)

Fluxo exigido pelo professor: **Commit → Testes/SAST → Build/Deploy → Visualização no Dashboard.**

## 1. Preparação (véspera e antes de entrar na sala)

- [ ] Docker Desktop instalado e aberto (**testar no computador que será usado na apresentação**)
- [ ] `.env` criado com `POSTGRES_PASSWORD` e `GRAFANA_ADMIN_PASSWORD`
- [ ] Secrets `POSTGRES_PASSWORD` e `GRAFANA_ADMIN_PASSWORD` criados no Environment `homologacao`
- [ ] Stack local no ar: `docker compose up -d` e o Grafana aberto em http://localhost:3000
- [ ] Uma versão já publicada no GHCR (ex.: `v1.1.0`) e a stack local rodando nela
- [ ] **Rodar o pipeline completo uma vez na véspera.** Se uma CVE nova tiver sido publicada, o `pip-audit` ou o Trivy reprovam, e é melhor descobrir antes da apresentação
- [ ] Pacote do GHCR público, ou `docker login ghcr.io` já feito na máquina
- [ ] Abas abertas: página de PRs, aba Actions, Grafana, o app em http://localhost:8000
- [ ] Prints dos pipelines verdes salvos como plano B
- [ ] Terminal com a pasta do projeto aberta e o gerador de tráfego pronto
- [ ] Branch `demo/sast-falha` pronta (ver passo 5) e a branch da alteração do passo 2 criada

Os tempos abaixo são estimativas. **Cronometre no ensaio** e ajuste.

## 2. Roteiro (cerca de 10 a 15 minutos)

**Passo 1: mostrar o estado atual (1 min).** No Grafana, mostre o dashboard com
a versão atual no painel "Versão em execução". Em um terminal, deixe o tráfego rodando:

```powershell
python scripts/generate_traffic.py --url http://localhost:8000 --duration 600 --rps 5
```

Explique os painéis: tráfego, latência (p50, p95, p99), taxa de erros, CPU e
memória, logs.

**Passo 2: fazer uma alteração no código (1 min).** Em uma branch nova, faça uma
mudança visível, por exemplo o texto do título em `app/static/index.html`:

```powershell
git checkout -b feature/demo-ao-vivo
# edite o título em app/static/index.html e salve
git add app/static/index.html
git commit -m "feat: altera o texto do título para a demonstração"
git push origin feature/demo-ao-vivo
```

**Passo 3: abrir o PR e mostrar o CI (3 a 5 min).** Abra o Pull Request. Na
seção *Checks*, mostre os jobs rodando: `test`, `sast-bandit`,
`dependency-scan`, `container-scan`, `docker-build` e `compose-smoke-test`.
Enquanto roda, explique o que cada um verifica (tabela do README). Peça a
aprovação ao colega e faça o merge.

**Passo 4: lançar a versão (1 min).**

```powershell
git checkout main
git pull
git tag v1.1.1
git push origin v1.1.1
```

**Passo 5: mostrar o CD (3 a 5 min).** Em *Actions → cd*, acompanhe:
gate de segurança do Trivy → build e push no GHCR → Release → deploy em
homologação → verificação de observabilidade. Abra o resumo da execução e mostre a
tabela com versão, tráfego, taxa de erros e latência.

**Passo 6: deploy local e dashboard (1 min).**

```powershell
.\scripts\deploy-local.ps1 -Version 1.1.1
```

Atualize o Grafana: o painel "Versão em execução" passa a mostrar `1.1.1`, e
o tráfego continua nos gráficos. Recarregue http://localhost:8000 e mostre a
mudança do título.

## 3. Extras que impressionam (use se sobrar tempo)

**O gate de segurança funcionando.** Deixe pronta uma branch `demo/sast-falha`
com uma linha insegura em `app/main.py`:

```python
password = "admin123"
```

Abra o PR e mostre o job `sast-bandit` **vermelho**, com o achado no log
(senha fixa no código). É a prova de que o pipeline barra código inseguro.

**O rollback.** Em *Actions → cd → Run workflow*, informe a versão anterior
(ex.: `1.1.0`) e mostre o deploy verde, com a evidência já documentada em
[ROLLBACK.md](ROLLBACK.md).

## 4. Plano B

- **Pipeline lento ou instável:** mostre os prints e as execuções verdes da véspera na aba Actions.
- **Docker local com problema:** mostre as métricas pelo resumo da execução do `cd` (tabela gerada pelo `observability_check.py`) e o JSON do dashboard.
- **Internet fraca:** tenha o repositório clonado e os prints do dashboard prontos.

## 5. Perguntas prováveis e respostas curtas

- **Por que Bandit e Trivy?** Bandit analisa o código-fonte (SAST); Trivy olha segredos, o Dockerfile e a imagem pronta. São complementares.
- **O que o SAST achou de verdade?** Geração do código curto com `random` (previsível). Foi trocada por `secrets`.
- **E nas dependências?** 18 ocorrências em 3 pacotes (`starlette`, `pytest`, `python-dotenv`). Foram atualizados e hoje o scan é zero.
- **Por que não usar a ação oficial do Trivy?** Em março de 2026 as tags dela foram adulteradas num ataque. Usamos a imagem com versão fixada que o aviso oficial indica como segura.
- **Onde ficam as senhas?** Nos Secrets do GitHub (Environment `homologacao`) e no `.env` local, que não vai para o Git.
- **Como vocês sabem que o deploy deu certo?** Smoke test (encurta um link e confere o redirecionamento) e a verificação de métricas e dashboard.
- **Por que o ambiente é simulado?** Roda na máquina temporária do GitHub Actions, permitido pelo enunciado. O deploy local repete o mesmo processo com a mesma imagem publicada.
- **Qual a diferença entre métrica e log?** Métrica é número agregado no tempo (tráfego, latência); log é o registro de cada evento (cada requisição).
- **O que a taxa de erros mede?** Respostas 4xx e 5xx sobre o total de requisições.
