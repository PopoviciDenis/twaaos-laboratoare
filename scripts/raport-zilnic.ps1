$Data = Get-Date -Format "yyyy-MM-dd"
New-Item -ItemType Directory -Force -Path "rapoarte" | Out-Null
$Raport = "rapoarte/$Data.md"

$Modificari = git diff --name-only HEAD~1 2>$null
if (-not $Modificari) {
    Write-Host "Nu există modificări Git recente sau repository-ul nu are commit-uri suficiente."
    exit 0
}

$Rezultat = $Modificari | gemini -p "Generează un raport zilnic în limba română pe baza acestor fișiere modificate. Explică ce s-a lucrat, pe categorii, și ce pași urmează." --output-format json
$Json = $Rezultat | ConvertFrom-Json
$Json.response | Out-File -Encoding utf8 $Raport
"`n---`nTokeni consumați: $($Json.stats.models.PSObject.Properties.Value.tokens.total)" | Out-File -Append -Encoding utf8 $Raport
Write-Host "Raport generat: $Raport"
