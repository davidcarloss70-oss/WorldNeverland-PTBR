param([string]$lista, [string]$pasta)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType = WindowsRuntime]
$null = [Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType = WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
function Wait-Op($op, $tipo) { $t = $asTask.MakeGenericMethod($tipo).Invoke($null, @($op)); $t.Wait(); $t.Result }
$s = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$todas = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices
New-Item -ItemType Directory -Force $pasta | Out-Null
foreach ($linha in Get-Content -Encoding UTF8 $lista) {
    $nome, $ritmo, $tom, $voz, $texto = $linha -split '\|', 5
    $s.Voice = $todas | Where-Object { $_.DisplayName -eq "Microsoft $voz" } | Select-Object -First 1
    $s.Options.SpeakingRate = [double]::Parse($ritmo, [cultureinfo]::InvariantCulture)
    $s.Options.AudioPitch = [double]::Parse($tom, [cultureinfo]::InvariantCulture)
    $st = Wait-Op ($s.SynthesizeTextToStreamAsync($texto)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
    $r = New-Object Windows.Storage.Streams.DataReader($st.GetInputStreamAt(0))
    $null = Wait-Op ($r.LoadAsync([uint32]$st.Size)) ([uint32])
    $b = New-Object byte[] $st.Size
    $r.ReadBytes($b)
    [IO.File]::WriteAllBytes((Join-Path $pasta "$nome.wav"), $b)
}
