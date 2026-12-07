param(
    [Parameter(Mandatory = $true)]
    [string]$InputWav,
    [Parameter(Mandatory = $true)]
    [string]$OutputJson
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech

$culture = [System.Globalization.CultureInfo]::GetCultureInfo("zh-CN")
$recognizer = New-Object System.Speech.Recognition.SpeechRecognitionEngine($culture)
$recognizer.MaxAlternates = 1
$recognizer.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
$recognizer.SetInputToWaveFile($InputWav)

$items = New-Object System.Collections.Generic.List[object]
$index = 0

while ($true) {
    $result = $recognizer.Recognize()
    if ($null -eq $result) {
        break
    }
    $text = $result.Text.Trim()
    if (-not $text) {
        continue
    }
    $index += 1
    $start = [double]$result.Audio.AudioPosition.TotalSeconds
    $end = $start + [double]$result.Audio.AudioDuration.TotalSeconds
    $items.Add([ordered]@{
        transcript_id = "TR-{0:D3}" -f $index
        start_seconds = [math]::Round($start, 3)
        end_seconds = [math]::Round($end, 3)
        text = $text
        confidence = [math]::Round([double]$result.Confidence, 4)
        engine = "windows_speech_zh_cn"
    })
}

$recognizer.Dispose()
$json = $items | ConvertTo-Json -Depth 6
[System.IO.File]::WriteAllText(
    $OutputJson,
    $json,
    (New-Object System.Text.UTF8Encoding($false))
)
