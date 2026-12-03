$ErrorActionPreference = 'Stop'

$runtimeDir = Join-Path $PSScriptRoot 'data\demo-runtime'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    $python = Join-Path $PSScriptRoot '..\_rowsetta-encoded-url-check-c7a24aa8\python\Scripts\python.exe'
}
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'The project Python environment is missing. Check .venv or the prepared environment next to the project.'
}

$launchEnvironment = @{
    OLLAMA_HOST = '127.0.0.1:11439'
    OLLAMA_MODEL = 'qwen2.5-coder:7b-instruct-q4_K_M'
    OLLAMA_MODELS = Join-Path $runtimeDir 'models'
    OLLAMA_NO_CLOUD = '1'
    ROWSETTA_BACKEND = 'ollama'
    ROWSETTA_DB = Join-Path $runtimeDir 'rowsetta.sqlite'
}
if (-not (Test-Path -LiteralPath $launchEnvironment.ROWSETTA_DB -PathType Leaf)) {
    throw "The prepared SQLite database is missing at $($launchEnvironment.ROWSETTA_DB)."
}

function Get-OllamaTags($serviceUrl) {
    try {
        Invoke-RestMethod -Uri "$serviceUrl/api/tags" -TimeoutSec 2 -UseBasicParsing
    } catch {
        $null
    }
}

$serviceUrl = "http://$($launchEnvironment.OLLAMA_HOST)"
$savedEnvironment = @{}
$ollamaProcess = $null
Push-Location -LiteralPath $PSScriptRoot
try {
    foreach ($name in $launchEnvironment.Keys) {
        $savedEnvironment[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
        [Environment]::SetEnvironmentVariable($name, $launchEnvironment[$name], 'Process')
    }

    $tags = Get-OllamaTags $serviceUrl
    if ($null -eq $tags) {
        $ollamaExe = Join-Path $runtimeDir 'ollama\ollama.exe'
        $ollamaLog = Join-Path $runtimeDir 'launcher-ollama.log'
        Write-Host 'Starting Ollama...'
        $ollamaProcess = Start-Process -FilePath $ollamaExe -ArgumentList 'serve' `
            -WindowStyle Hidden -PassThru -RedirectStandardError $ollamaLog

        $deadline = [DateTime]::UtcNow.AddSeconds(30)
        do {
            Start-Sleep -Milliseconds 250
            $tags = Get-OllamaTags $serviceUrl
        } until ($null -ne $tags -or $ollamaProcess.HasExited -or [DateTime]::UtcNow -ge $deadline)

        if ($null -eq $tags) {
            throw "Ollama did not start at $serviceUrl. See $ollamaLog."
        }
    }

    if ($tags.models.name -notcontains $launchEnvironment.OLLAMA_MODEL) {
        throw "The model $($launchEnvironment.OLLAMA_MODEL) is missing from Ollama at $serviceUrl."
    }

    & $python -m streamlit run app.py --server.address 127.0.0.1
    $streamlitExit = $LASTEXITCODE
} finally {
    if ($null -ne $ollamaProcess -and -not $ollamaProcess.HasExited) {
        Stop-Process -InputObject $ollamaProcess -ErrorAction SilentlyContinue
    }
    foreach ($name in $savedEnvironment.Keys) {
        [Environment]::SetEnvironmentVariable($name, $savedEnvironment[$name], 'Process')
    }
    Pop-Location
}
exit $streamlitExit
