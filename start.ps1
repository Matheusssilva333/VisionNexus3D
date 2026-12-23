$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Iniciando Vision Nexus 3D (Flask + Angular CLI)..." -ForegroundColor DarkYellow

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; .\.venv\Scripts\python.exe app.py"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm start"

Write-Host "Backend Flask:  http://127.0.0.1:5000/api/health" -ForegroundColor Cyan
Write-Host "Frontend Loja:  http://localhost:4200" -ForegroundColor Green
