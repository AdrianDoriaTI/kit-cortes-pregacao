# Mostra o que a máquina tem e o que falta. Não instala nada.
function Ver($nome, $bloco) {
    try { $v = & $bloco 2>$null | Select-Object -First 1 } catch { $v = $null }
    if ($v) { "OK     $nome : $v" } else { "FALTA  $nome" }
}
Ver 'Windows'        { (Get-CimInstance Win32_OperatingSystem).Caption }
Ver 'Placa NVIDIA'   { nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader }
Ver 'Memória RAM'    { '{0:N0} GB' -f ((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB) }
Ver 'Espaço livre'   { '{0:N0} GB' -f ((Get-Item $PSScriptRoot).PSDrive.Free / 1GB) }
Ver 'Python 3.13'    { py -3.13 --version }
Ver 'FFmpeg'         { ffmpeg -version }
Ver 'NVENC no FFmpeg' { ffmpeg -hide_banner -encoders | Select-String h264_nvenc }
Ver 'yt-dlp'         { yt-dlp --version }
Ver 'Git'            { git --version }
Ver 'faster-whisper' { & "$env:LOCALAPPDATA\edicao-cortes\venv\Scripts\python.exe" -c "import faster_whisper as f; print(f.__version__)" }
Ver 'RTK (opcional)' { rtk --version }
