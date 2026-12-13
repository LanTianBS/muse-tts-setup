param(
    [ValidatePattern("^[a-zA-Z0-9_-]{1,40}$")][string]$VoiceId = "custom",
    [ValidateSet("ja","zh-TW")][string]$ReferenceLanguage = "ja",
    [string]$AssetCache,
    [string]$TestText,
    [ValidateSet('auto','cpu','cuda')][string]$Device = 'auto',
    [ValidateRange(1,65535)][int]$Port = 9890,
    [switch]$CopyToken,
    [switch]$Stop
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$env:PSModulePath = (Join-Path $PSHOME 'Modules') + ';' + $env:PSModulePath
Set-Location -LiteralPath $PSScriptRoot
$local = Join-Path $PSScriptRoot '.local'
$secretFile = Join-Path $local 'token.dpapi'
foreach ($itemPath in @($local, $secretFile, (Join-Path $local 'voice-asset-digest.txt'), (Join-Path $local "runtime-$Port"), (Join-Path $local 'server.log'), (Join-Path $local "server-$Port.log"))) {
    $item = Get-Item -LiteralPath $itemPath -Force -ErrorAction SilentlyContinue
    if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "The deployment state must not use links: $itemPath"
    }
}

if ($Stop) {
    $active = Join-Path $local "server-$Port.active"
    if (-not (Test-Path -LiteralPath $active)) { throw "No Muse TTS Setup service marker on port $Port." }
    [IO.File]::WriteAllText((Join-Path $local "stop-$Port"), '')
    Write-Host "Stop requested on port $Port."
    return
}

if ($CopyToken) {
    if (-not (Test-Path -LiteralPath $secretFile)) { throw 'Run Deploy.cmd first.' }
    $secure = (Get-Content -LiteralPath $secretFile -Raw).Trim() | ConvertTo-SecureString
    Add-Type -AssemblyName System.Windows.Forms
    [Windows.Forms.Clipboard]::SetText([Net.NetworkCredential]::new('', $secure).Password)
    Write-Host 'API token copied to clipboard.'
    return
}

$reference = Join-Path $PSScriptRoot 'voice'
New-Item -ItemType Directory -Path $reference -Force | Out-Null
$audioFile = Join-Path $reference 'reference.wav'
$textFile = Join-Path $reference 'reference.txt'
if (-not (Test-Path -LiteralPath $audioFile) -and -not (Test-Path -LiteralPath $textFile)) {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'examples/kokoro-reference.wav') -Destination $audioFile
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'examples/kokoro-reference.txt') -Destination $textFile
    Write-Host '已準備 Kokoro 日文示範參考音。'
}
foreach ($name in @('reference.wav', 'reference.txt')) {
    if (-not (Test-Path -LiteralPath (Join-Path $reference $name) -PathType Leaf)) {
        throw "Missing voice/$name. Put one WAV and its transcript in the voice folder, then run Deploy.cmd again."
    }
}
if (-not $PSBoundParameters.ContainsKey('TestText')) {
    $TestText = Read-Host '要自訂試聽文字嗎？建議輸入一句日文，直接按 Enter 使用預設句'
}
$TestText = ([string]$TestText).Trim()
if ($TestText.Length -gt 500) { throw '試聽文字最多 500 字。' }
New-Item -ItemType Directory -Path $local -Force | Out-Null

function Find-Uv {
    $cmd = Get-Command uv.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'Microsoft/WinGet/Links/uv.exe'),
        (Join-Path ([Environment]::GetFolderPath('UserProfile')) '.local/bin/uv.exe')
    )
    return $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
}
function Invoke-Checked {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$([IO.Path]::GetFileName($Executable)) failed (exit $LASTEXITCODE)." }
}

$tcp = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $Port)
try { $tcp.Start() } catch { throw "Port $Port is already in use. Stop the previous server or use -Port with another number." } finally { $tcp.Stop() }

$uv = Find-Uv
if (-not $uv) {
    Invoke-Checked (Get-Command winget.exe).Source @('install','--id','astral-sh.uv','--exact','--source','winget','--scope','user','--accept-package-agreements','--accept-source-agreements')
    $uv = Find-Uv
    if (-not $uv) { throw 'uv installed. Close this window and open Deploy.cmd again.' }
}

$flavor = 'cpu'
if ($Device -ne 'cpu') {
    $smi = Get-Command nvidia-smi.exe -ErrorAction SilentlyContinue
    $report = if ($smi) { & $smi.Source 2>$null | Out-String } else { '' }
    $cuda = [regex]::Match($report, 'CUDA (?:UMD )?Version:\s*(\d+\.\d+)')
    if ($Device -eq 'cuda' -or ($cuda.Success -and ([version]$cuda.Groups[1].Value -ge [version]'13.2'))) {
        $flavor = 'cu132'
    }
}

$venv = Join-Path $PSScriptRoot $(if ($flavor -eq "cpu") { ".venv-cpu" } else { ".venv" })
$python = Join-Path $venv 'Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    Invoke-Checked $uv @('venv','--python','3.12',$venv)
}
try {
    Invoke-Checked $uv @('pip','install','--python',$python,'--index-url',"https://download.pytorch.org/whl/$flavor","torch==2.15.0+$flavor","torchaudio==2.11.1+$flavor")
    if ($flavor -eq 'cu132') {
        Invoke-Checked $python @('-c',"import torch; torch.empty(1, device='cuda')")
    }
} catch {
    if ($Device -ne 'auto' -or $flavor -eq 'cpu') { throw }
    Write-Host 'CUDA unavailable. Installing the CPU version.'
    $flavor = 'cpu'
    $venv = Join-Path $PSScriptRoot '.venv-cpu'
    $python = Join-Path $venv 'Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $python)) { Invoke-Checked $uv @('venv','--python','3.12',$venv) }
    Invoke-Checked $uv @('pip','install','--python',$python,'--index-url','https://download.pytorch.org/whl/cpu','torch==2.15.0+cpu','torchaudio==2.11.1+cpu')
}
Invoke-Checked $uv @('pip','install','--python',$python,'-r','requirements.txt','-c','constraints-win.txt')

$assets = Join-Path $local 'voice-assets'
$prepare = @('prepare_assets.py',$reference,$assets)
if ($AssetCache) { $prepare += @('--cache',(Resolve-Path -LiteralPath $AssetCache).Path) }
Invoke-Checked $python $prepare
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $hash = [BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes((Join-Path $assets 'manifest.json')))).Replace('-', '').ToLowerInvariant()
} finally { $sha.Dispose() }
$hash | Set-Content -LiteralPath (Join-Path $local 'voice-asset-digest.txt') -Encoding ascii

$previous = $env:VOICE_API_TOKEN
if (-not $previous) {
    if (Test-Path -LiteralPath $secretFile) {
        $secure = (Get-Content -LiteralPath $secretFile -Raw).Trim() | ConvertTo-SecureString
    } else {
        $random = New-Object byte[] 32
        $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
        try { $rng.GetBytes($random) } finally { $rng.Dispose() }
        $secure = ConvertTo-SecureString ([Convert]::ToBase64String($random)) -AsPlainText -Force
        $secure | ConvertFrom-SecureString | Set-Content -LiteralPath $secretFile -Encoding ascii
    }
    $env:VOICE_API_TOKEN = [Net.NetworkCredential]::new('', $secure).Password
}
$previousTestText = $env:MUSE_TTS_TEST_TEXT
try {
    $env:MUSE_TTS_TEST_TEXT = $TestText
    if ($flavor -eq 'cpu') { $Device = 'cpu' }
    Invoke-Checked $python @('-u','run_server.py','--device',$Device,'--port',"$Port",'--voice-id',$VoiceId,'--reference-language',$ReferenceLanguage)
} finally {
    $env:VOICE_API_TOKEN = $previous
    $env:MUSE_TTS_TEST_TEXT = $previousTestText
}

