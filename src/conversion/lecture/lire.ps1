# Moteur de lecture de Windows. Sans dossier : ses langues, une par ligne (code, tabulation, nom). Avec un dossier : lit
# chaque .png et écrit à côté un .txt, un mot par ligne (x, y, largeur, hauteur, mot), une ligne vide entre deux lignes lues.
param([string]$Sortie, [string]$Dossier, [string]$Langue)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Foundation, ContentType = WindowsRuntime]
if (-not $Dossier) {
  $lignes = foreach ($l in [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages) { $l.LanguageTag + "`t" + $l.NativeName }
  [IO.File]::WriteAllText($Sortie, ($lignes -join "`n"))
  exit 0
}
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
function Wait-Operation($operation, $genre) { $asTask.MakeGenericMethod($genre).Invoke($null, @($operation)).GetAwaiter().GetResult() }
$moteur = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language $Langue))
if (-not $moteur) { exit 3 }
foreach ($f in Get-ChildItem -LiteralPath $Dossier -Filter *.png | Sort-Object Name) {
  $fichier = Wait-Operation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile])
  $flux = Wait-Operation ($fichier.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
  $decodeur = Wait-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($flux)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $image = Wait-Operation ($decodeur.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $lu = Wait-Operation ($moteur.RecognizeAsync($image)) ([Windows.Media.Ocr.OcrResult])
  $lignes = foreach ($ligne in $lu.Lines) {
    foreach ($mot in $ligne.Words) { $b = $mot.BoundingRect; '{0}{5}{1}{5}{2}{5}{3}{5}{4}' -f [int]$b.X, [int]$b.Y, [int]$b.Width, [int]$b.Height, $mot.Text, "`t" }
    ''
  }
  [IO.File]::WriteAllText([IO.Path]::ChangeExtension($f.FullName, '.txt'), ($lignes -join "`n"))
  $image.Dispose(); $flux.Dispose()
  [Console]::Out.WriteLine('page')
}
