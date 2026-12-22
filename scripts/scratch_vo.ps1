<#
.SYNOPSIS
Synthesise each VO line of a spot file to a WAV scratch track (Windows only).
.DESCRIPTION
Uses the System.Speech synthesiser that ships with Windows PowerShell 5.1. Output is
written to files; nothing is played. A synthetic read is for edit timing only: it is
not a substitute for calibrating against the booked voice artist.
.EXAMPLE
powershell -NoProfile -ExecutionPolicy Bypass -File scratch_vo.ps1 -Spot spot.json -Out out/vo
#>
param(
    [Parameter(Mandatory = $true)][string]$Spot,
    [Parameter(Mandatory = $true)][string]$Out,
    [string]$Voice,
    [ValidateRange(-10, 10)][int]$Rate = 0
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$data = Get-Content -LiteralPath $Spot -Raw -Encoding UTF8 | ConvertFrom-Json
$target = New-Item -ItemType Directory -Force -Path $Out
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    if ($Voice) { $synth.SelectVoice($Voice) }
    $synth.Rate = $Rate
    foreach ($line in $data.vo) {
        $text = if ($line.spoken) { $line.spoken } else { $line.text }
        $text = $text -replace '\[[^\]]*\]', ' '
        $file = Join-Path $target.FullName ($line.id + '.wav')
        $synth.SetOutputToWaveFile($file)
        $synth.Speak($text)
        $synth.SetOutputToNull()
        Write-Output ($line.id + '.wav')
    }
}
finally { $synth.Dispose() }
