# Checklist — Avaliação A3 (09/12/2026)

## Já feito no código
- [x] SAST (Bandit), scan de dependências (pip-audit) e Trivy (segredos, Dockerfile e imagem) no `ci.yml`
- [x] Gate de segurança do Trivy antes de publicar a imagem (`cd.yml`)
- [x] Aplicação instrumentada: `/metrics` (Prometheus) e logs em JSON
- [x] Prometheus, Grafana, Loki e Alloy no `docker-compose.yml`
- [x] Dashboard provisionado (tráfego, latência, erros, recursos, versão e logs)
- [x] README com arquitetura, diagramas, execução local, análise de riscos e post-mortem
- [x] Roteiro da apresentação em `docs/ROTEIRO_DEMO.md`

## Gabriel (Desenvolvedor)
- [ ] Copiar os arquivos do pacote para o projeto (branch `feature/a3-devsecops-observabilidade`)
- [ ] Rodar `docker compose up --build` e ver o dashboard com tráfego
- [ ] Rodar os testes: `$env:TESTING='true'; python -m pytest -v`
- [ ] Abrir o PR e conferir os 6 jobs do CI verdes

## Daniel (Operações/Infraestrutura)
- [ ] Criar o secret `GRAFANA_ADMIN_PASSWORD` no Environment `homologacao` (o `POSTGRES_PASSWORD` já existe)
- [ ] Lançar a `v1.1.0` e conferir o `cd` verde, com o resumo da observabilidade
- [ ] Tornar o pacote do GHCR público (ou fazer `docker login ghcr.io` na máquina da apresentação)
- [ ] Tirar prints: Actions (CI e CD), Packages, Releases e o resumo do deploy

## Alex (Qualidade)
- [ ] Testar o fluxo no navegador (encurtar, copiar, abrir o link curto)
- [ ] Conferir o dashboard no Grafana com o gerador de tráfego rodando
- [ ] Preparar a branch `demo/sast-falha` e conferir o Bandit vermelho
- [ ] Preencher a análise de riscos com algum risco que o grupo queira acrescentar

## Todo o grupo
- [ ] Ensaiar a demonstração completa pelo menos uma vez, cronometrando
- [ ] Rodar o pipeline completo na véspera (CVEs novas podem reprovar o scan)
- [ ] Definir quem fala em cada passo do `docs/ROTEIRO_DEMO.md`
