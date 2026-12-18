# Instala o editor visual (opcional). Uso: powershell -ExecutionPolicy Bypass -File opcional\editor\instalar-editor.ps1 -Nome "Meu Studio"
param([Parameter(Mandatory)][ValidatePattern('^[\w \-]+$')][string]$Nome)
$ErrorActionPreference = 'Stop'
$aqui = $PSScriptRoot
$motor = (Resolve-Path (Join-Path $aqui '..\..\motor')).Path
$utf8 = New-Object Text.UTF8Encoding $false

$html = [IO.File]::ReadAllText("$aqui\index.html", $utf8).Replace('{NOME_DO_APP}', $Nome)
[IO.File]::WriteAllText("$motor\index.html", $html, $utf8)
foreach ($f in 'recursos.js','estilo.css','modelo-gameplay.json') { Copy-Item "$aqui\$f" "$motor\$f" -Force }
$vbs = [IO.File]::ReadAllText("$aqui\abrir.vbs.modelo", $utf8).Replace('{NOME}', $Nome)
[IO.File]::WriteAllText("$motor\abrir.vbs", $vbs, [Text.Encoding]::Unicode)

$sh = New-Object -ComObject WScript.Shell
foreach ($pasta in @([Environment]::GetFolderPath('Programs'), [Environment]::GetFolderPath('Desktop'))) {
  $l = $sh.CreateShortcut((Join-Path $pasta "$Nome.lnk"))
  $l.TargetPath = "$env:WINDIR\System32\wscript.exe"
  $l.Arguments = '"' + "$motor\abrir.vbs" + '"'
  $l.WorkingDirectory = $motor
  $l.Save()
}
Write-Host "Pronto: abra '$Nome' pela Área de Trabalho."
