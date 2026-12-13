# Instala o necessário (Windows 10/11 + placa NVIDIA). Rodar nesta pasta:
#   powershell -ExecutionPolicy Bypass -File instalar.ps1
$ErrorActionPreference = 'Stop'
if (-not (Get-Command nvidia-smi -ErrorAction SilentlyContinue)) { throw 'Placa de vídeo NVIDIA não encontrada. O kit usa a placa, não o processador.' }
foreach ($id in 'Python.Python.3.13', 'Gyan.FFmpeg', 'yt-dlp.yt-dlp', 'Git.Git') {
    winget install -e --id $id --accept-source-agreements --accept-package-agreements
}
$env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
$venv = Join-Path $env:LOCALAPPDATA 'edicao-cortes\venv'
if (-not (Test-Path $venv)) { py -3.13 -m venv $venv }
& (Join-Path $venv 'Scripts\pip.exe') install faster-whisper nvidia-cublas-cu12 nvidia-cudnn-cu12
Write-Host 'Pronto. Abra esta pasta no Claude Code ou no Codex.'
