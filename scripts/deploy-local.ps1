<#
Deploy local de uma versão já publicada no GHCR (usado na demonstração ao vivo).
Faz o mesmo que o job "deploy-homologacao" do pipeline, mas na sua máquina,
para o Grafana local passar a mostrar a nova versão.

Uso (PowerShell, na raiz do projeto, com o Docker Desktop aberto):
    .\scripts\deploy-local.ps1 -Version 1.1.0

Se o pacote no GHCR for privado, faça login antes:
    docker login ghcr.io -u SEU_USUARIO     (senha: um token com permissão read:packages)
#>
param(
    [Parameter(Mandatory = $true)][string]$Version,
    [string]$Image = "ghcr.io/ltbirdyy/devops"
)

$ErrorActionPreference = "Stop"
$Version = $Version.TrimStart("v")

$env:APP_IMAGE = "${Image}:${Version}"
$env:APP_VERSION = $Version

Write-Host "Implantando $($env:APP_IMAGE)..."
docker compose pull app
docker compose up -d --no-build
Write-Host "Pronto. Aplicação: http://localhost:8000  |  Grafana: http://localhost:3000"
