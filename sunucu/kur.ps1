# Bir kez çalıştırılır (kur.cmd'ye çift tıklayın): sunucuyu kurar, GitHub anahtarını Cloudflare'e gizli kaydeder, kullanılacak linki üretir.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
Write-Host "1/3 Sunucu kuruluyor..."
& npx.cmd wrangler deploy
if ($LASTEXITCODE -ne 0) { throw "Sunucu kurulamadı." }
Write-Host "`n2/3 GitHub anahtarı. Açılan sayfada 'Only select repositories' ile yalnız yapay-zeka-gundemi seçin, 'Generate token' deyin, anahtarı kopyalayın."
Start-Process "https://github.com/settings/personal-access-tokens/new?name=yapay-zeka-gundemi&issues=write&expires_in=366"
do {
  $gizli = Read-Host "Anahtarı buraya yapıştırıp Enter'a basın (ekranda görünmez)" -AsSecureString
  $anahtar = (New-Object System.Net.NetworkCredential("", $gizli)).Password.Trim()
} until ($anahtar -match '^github_pat_\w{20,}$')
$b = New-Object byte[] 18
$rng = [Security.Cryptography.RandomNumberGenerator]::Create(); $rng.GetBytes($b)
$kod = [Convert]::ToBase64String($b).Replace("+", "-").Replace("/", "_")
@{ GITHUB_ANAHTARI = $anahtar; ERISIM_KODU = $kod } | ConvertTo-Json -Compress | & npx.cmd wrangler secret bulk
if ($LASTEXITCODE -ne 0) { throw "Anahtar kaydedilemedi." }
$link = "https://meri999.github.io/yapay-zeka-gundemi/#k=$kod"
$dosya = Join-Path (Split-Path (Split-Path $PSScriptRoot)) "Haber ekleme linki.txt"  # deponun dışında: link herkese açık olmamalı
Set-Content -LiteralPath $dosya -Value $link -Encoding UTF8
Set-Clipboard $link
Write-Host "`n3/3 Bitti. Link panoya kopyalandı ve şu dosyaya yazıldı: $dosya`n$link"
