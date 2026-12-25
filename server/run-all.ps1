# Launches PC Shopping: Docker infrastructure, Java services, AI service, and web frontend.
$ErrorActionPreference = 'Stop'
$BackendDir = $PSScriptRoot
Set-Location -Path $BackendDir

$FrontendDir = Join-Path $PSScriptRoot '..\client'
$AiDir = Join-Path $PSScriptRoot '..\ai-service'
$AiPort = 8000
$AiHealthUrl = "http://127.0.0.1:$AiPort/api/v1/health"
$FrontendPort = 3000
$EurekaPort = 8761
$PortWaitTimeoutSeconds = 180
$PortPollIntervalSeconds = 3
$ServiceStartDelaySeconds = 5
$BusinessServices = @('identity-service', 'catalog-service', 'order-service', 'payment-service', 'promotion-service', 'search-service', 'sync-service', 'media-service')

function Wait-ForPort([int]$Port, [int]$TimeoutSeconds) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-NetConnection -ComputerName localhost -Port $Port -InformationLevel Quiet -WarningAction SilentlyContinue) { return }
        Start-Sleep -Seconds $PortPollIntervalSeconds
    }
    throw "Port $Port did not open within $TimeoutSeconds seconds."
}

function Start-Service([string]$Module) {
    Write-Host "Starting $Module ..."
    # Child windows inherit the environment variables loaded below. Each service also writes
    # logs/<module>.log (lines carry the traceId), so one traceId can be grepped across all services.
    Start-Process powershell -WorkingDirectory $PSScriptRoot -ArgumentList '-NoExit', '-Command', "`$Host.UI.RawUI.WindowTitle='$Module'; `$env:LOGGING_FILE_NAME='$PSScriptRoot\logs\$Module.log'; mvn -pl $Module spring-boot:run"
}

function Start-Frontend {
    if (-not (Test-Path $FrontendDir)) {
        Write-Warning "Frontend not found at $FrontendDir; skipping it."
        return
    }
    $dir = (Resolve-Path $FrontendDir).Path
    Write-Host "Starting web-frontend ($dir) ..."
    # yarn install keeps node_modules in step with yarn.lock after a pull or a branch switch; it is quick when nothing changed.
    Start-Process powershell -WorkingDirectory $dir -ArgumentList '-NoExit', '-Command', "`$Host.UI.RawUI.WindowTitle='web-frontend'; yarn install --frozen-lockfile; yarn dev"
}

function Test-AiHealth {
    try {
        $health = Invoke-RestMethod -Uri $AiHealthUrl -TimeoutSec 2
        return $health.data.status -eq 'ok'
    } catch {
        return $false
    }
}

function Start-AiService {
    if (Test-AiHealth) {
        Write-Host "AI service is already running at $AiHealthUrl."
        return
    }
    if (-not (Test-Path (Join-Path $AiDir 'pyproject.toml'))) {
        throw "AI service checkout not found at $AiDir."
    }
    $uv = (Get-Command uv -CommandType Application).Source
    docker compose exec -T -e POSTGRES_MULTIPLE_DATABASES=ai_db postgres bash /docker-entrypoint-initdb.d/init-multiple-databases.sh
    if ($LASTEXITCODE -ne 0) { throw 'Could not initialize ai_db.' }
    # Capture first, then check the exit code: piping into Select-Object -First 1 can leave $LASTEXITCODE non-zero.
    $postgresBindings = @(docker compose port postgres 5432)
    $portExit = $LASTEXITCODE
    $postgresBinding = $postgresBindings | Select-Object -First 1
    if ($portExit -ne 0 -or $postgresBinding -notmatch ':(\d+)\s*$') { throw 'Could not find the published PostgreSQL port.' }
    $postgresPort = $Matches[1]

    $logsDir = Join-Path $BackendDir 'logs'
    New-Item -ItemType Directory -Path $logsDir -Force | Out-Null
    $errorLog = Join-Path $logsDir 'ai-service.error.log'
    $previousDatabaseUrl = $env:AI_DATABASE_URL
    $previousModelsPath = $env:AI_MODELS_CONFIG_PATH
    $previousGeminiKey = $env:AI_GEMINI_API_KEY

    Push-Location $AiDir
    try {
        # AI runs on the host and uses the port published by this Compose project.
        $env:AI_DATABASE_URL = "postgresql+psycopg://postgres:postgres@127.0.0.1:$postgresPort/ai_db"
        $aiEnvFile = Join-Path (Get-Location).Path '.env'
        if (-not $env:AI_MODELS_CONFIG_PATH -and -not (Select-String -LiteralPath $aiEnvFile -Pattern '^\s*AI_MODELS_CONFIG_PATH\s*=\s*\S' -Quiet -ErrorAction SilentlyContinue)) {
            $env:AI_MODELS_CONFIG_PATH = 'models.example.yaml'
        }
        if (-not $env:AI_GEMINI_API_KEY -and -not (Select-String -LiteralPath $aiEnvFile -Pattern '^\s*AI_GEMINI_API_KEY\s*=\s*\S' -Quiet -ErrorAction SilentlyContinue)) {
            $workspaceEnv = Join-Path $BackendDir '..\.env'
            $key = Select-String -LiteralPath $workspaceEnv -Pattern '^\s*AI_GEMINI_API_KEY\s*=\s*(.+)$' -ErrorAction SilentlyContinue | Select-Object -Last 1
            if ($key) { $env:AI_GEMINI_API_KEY = $key.Matches[0].Groups[1].Value.Trim().Trim('"', "'") }
        }

        & $uv sync --frozen
        if ($LASTEXITCODE -ne 0) { throw 'AI dependency sync failed.' }

        # Psycopg's async driver needs a selector loop on Windows, including during Alembic.
        @'
import asyncio
from alembic import command
from alembic.config import Config
from ai_service.bootstrap_stateful import bootstrap

asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
command.upgrade(Config("alembic.ini"), "head")
asyncio.run(bootstrap())
'@ | & $uv run --no-sync python -
        if ($LASTEXITCODE -ne 0) { throw 'AI database migration or checkpoint setup failed.' }

        $serverCode = "import asyncio, uvicorn; asyncio.run(uvicorn.Server(uvicorn.Config('ai_service.main:app', host='127.0.0.1', port=$AiPort)).serve(), loop_factory=asyncio.SelectorEventLoop)"

        $aiProcess = Start-Process -FilePath $uv -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru `
            -ArgumentList 'run', '--no-sync', 'python', '-c', ('"{0}"' -f $serverCode) `
            -RedirectStandardOutput (Join-Path $logsDir 'ai-service.log') -RedirectStandardError $errorLog
    } finally {
        Pop-Location
        $env:AI_DATABASE_URL = $previousDatabaseUrl
        $env:AI_MODELS_CONFIG_PATH = $previousModelsPath
        $env:AI_GEMINI_API_KEY = $previousGeminiKey
    }

    $deadline = (Get-Date).AddSeconds($PortWaitTimeoutSeconds)
    while ((Get-Date) -lt $deadline -and -not $aiProcess.HasExited) {
        if (Test-AiHealth) {
            Write-Host "AI service is ready at $AiHealthUrl."
            return
        }
        Start-Sleep -Seconds $PortPollIntervalSeconds
    }
    throw "AI service did not become healthy. Check $errorLog."
}

Write-Host '1. Starting infrastructure...'
docker compose up -d
if ($LASTEXITCODE -ne 0) { throw 'docker compose failed. Is Docker Desktop running?' }

Write-Host '2. Loading .env...'
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Get-Content .env | Where-Object { $_ -match '^\s*([^#][^=]*)=(.*)$' } | ForEach-Object {
    Set-Item -Path "Env:$($Matches[1].Trim())" -Value $Matches[2].Trim()
}

Write-Host '3. Building...'
mvn clean install -DskipTests
if ($LASTEXITCODE -ne 0) { throw 'Maven build failed.' }

Write-Host '4. Starting discovery-server...'
Start-Service 'discovery-server'
Wait-ForPort -Port $EurekaPort -TimeoutSeconds $PortWaitTimeoutSeconds

Write-Host '5. Starting business services...'
foreach ($service in $BusinessServices) {
    Start-Service $service
    Start-Sleep -Seconds $ServiceStartDelaySeconds
}

Write-Host '6. Starting api-gateway...'
Start-Service 'api-gateway'

Write-Host '7. Starting ai-service...'
Start-AiService

Write-Host '8. Starting web-frontend...'
Start-Frontend

Write-Host "Done. Web: http://localhost:$FrontendPort  Gateway: http://localhost:8080  Eureka: http://localhost:$EurekaPort  AI: $AiHealthUrl"
Read-Host 'Press Enter to close this window'
