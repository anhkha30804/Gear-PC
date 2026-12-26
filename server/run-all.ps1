# Launches PC Shopping: Docker infrastructure, Java services, and web frontend.
$ErrorActionPreference = 'Stop'
$BackendDir = $PSScriptRoot
Set-Location -Path $BackendDir

$FrontendDir = Join-Path $PSScriptRoot '..\client'
$FrontendPort = 3000
$EurekaPort = 8761
$PortWaitTimeoutSeconds = 180
$PortPollIntervalSeconds = 3
$ServiceStartDelaySeconds = 5
# Memory: SerialGC needs far less than G1 for a small heap, and the first JIT level is enough for light work. Without
# a limit each JVM may take a quarter of the machine for its heap. Measured 2026-12-26 on promotion-service: 454 -> 345-375 MB.
$DefaultJvmOptions = '-Xms32m -Xmx256m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -XX:MinHeapFreeRatio=20 -XX:MaxHeapFreeRatio=40'
# The PC builder in catalog-service computes a lot: without the second JIT level a suggestion takes twice as long.
$JvmOptions = @{ 'catalog-service' = '-Xmx256m' }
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
    # The jar runs directly: with "mvn spring-boot:run" a Maven JVM stays open beside every service.
    $options = if ($JvmOptions.ContainsKey($Module)) { $JvmOptions[$Module] } else { $DefaultJvmOptions }
    $jar = "$PSScriptRoot\$Module\target\$Module-0.0.1-SNAPSHOT.jar"
    if (-not (Test-Path $jar)) { throw "Jar not found: $jar" }
    Start-Process powershell -WorkingDirectory $PSScriptRoot -ArgumentList '-NoExit', '-Command', "`$Host.UI.RawUI.WindowTitle='$Module'; `$env:LOGGING_FILE_NAME='$PSScriptRoot\logs\$Module.log'; & '$Java' $options -jar '$jar'"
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

# The java on the PATH may be another version than the JDK Maven builds with
$Java = if ($env:JAVA_HOME) { Join-Path $env:JAVA_HOME 'bin\java.exe' } else { 'java' }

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
if ($LASTEXITCODE -ne 0) { throw 'Maven build failed. If it cannot delete a jar, close the services that are still running.' }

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

Write-Host '7. Starting web-frontend...'
Start-Frontend

Write-Host "Done. Web: http://localhost:$FrontendPort  Gateway: http://localhost:8080  Eureka: http://localhost:$EurekaPort"
Read-Host 'Press Enter to close this window'
