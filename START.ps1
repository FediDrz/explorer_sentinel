$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
docker compose up --build -d
if ($LASTEXITCODE -ne 0) { throw 'Docker startup failed. Check Docker Desktop and logs.' }
docker compose ps
Write-Host 'Open http://localhost:5173/explorer after containers are ready.'
