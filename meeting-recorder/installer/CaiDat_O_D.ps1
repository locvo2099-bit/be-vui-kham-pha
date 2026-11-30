# Cài BienBan + Ollama + toàn bộ model AI lên ổ D (hoặc ổ khác).
# Cách dùng: bấm đúp CaiDat_O_D.bat (nằm cạnh BienBan.exe).
param([string]$Drive = "D:")

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Step($n, $msg) { Write-Host ""; Write-Host "=== Bước $n/5: $msg ===" -ForegroundColor Cyan }
function Fail($msg) { Write-Host ""; Write-Host "LỖI: $msg" -ForegroundColor Red; exit 1 }

if (-not (Test-Path "$Drive\")) {
    $Drive = Read-Host "Không thấy ổ $Drive. Nhập ổ muốn cài (vd. E:)"
    if (-not (Test-Path "$Drive\")) { Fail "Không tìm thấy ổ $Drive" }
}

$Root      = Join-Path "$Drive\" "BienBan"
$AppDir    = Join-Path $Root "App"
$OllamaDir = Join-Path $Root "Ollama"
$OllamaModels = Join-Path $Root "ollama-models"
$Here      = Split-Path -Parent $MyInvocation.MyCommand.Path

$freeGB = [math]::Round((Get-PSDrive $Drive.TrimEnd(':')).Free / 1GB, 1)
Write-Host "Cài vào: $Root   (ổ $Drive còn trống $freeGB GB, cần khoảng 10 GB)"
if ($freeGB -lt 9) { Fail "Ổ $Drive không đủ chỗ trống (cần khoảng 10 GB)." }

# ---------------------------------------------------------------- 1. App
Step 1 "Chép ứng dụng BienBan vào $AppDir"
if (-not (Test-Path (Join-Path $Here "BienBan.exe"))) { Fail "Hãy đặt file này cạnh BienBan.exe (trong thư mục đã giải nén)." }
New-Item -ItemType Directory -Force -Path $AppDir, $OllamaModels | Out-Null
if ((Resolve-Path $Here).Path.TrimEnd('\') -ne (Resolve-Path $AppDir).Path.TrimEnd('\')) {
    robocopy $Here $AppDir /E /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { Fail "Không chép được ứng dụng (robocopy mã $LASTEXITCODE)." }
}
# Bỏ dấu "tải từ Internet" để Windows không chặn BienBan.exe và các DLL đi kèm
Get-ChildItem -LiteralPath $Here, $AppDir -Recurse -File -ErrorAction SilentlyContinue | Unblock-File -ErrorAction SilentlyContinue
# Lưu cấu hình / model / cuộc họp trên ổ D, cho cả các lần mở sau
setx BIENBAN_HOME "$Root" | Out-Null
setx OLLAMA_MODELS "$OllamaModels" | Out-Null
$env:BIENBAN_HOME = $Root
$env:OLLAMA_MODELS = $OllamaModels

# ---------------------------------------------------------------- 2. Ollama
Step 2 "Tải và cài Ollama vào $OllamaDir"
$defaultDir = Join-Path $env:LOCALAPPDATA "Programs\Ollama"
function Find-Ollama {
    foreach ($d in @($OllamaDir, $defaultDir)) {
        if (Test-Path (Join-Path $d "ollama.exe")) { return $d }
    }
    return $null
}
$found = Find-Ollama
if (-not $found) {
    $setup = Join-Path $env:TEMP "OllamaSetup.exe"
    Write-Host "Đang tải Ollama (khoảng 1 GB)..."
    curl.exe -L --fail --progress-bar -o $setup "https://ollama.com/download/OllamaSetup.exe"
    if ($LASTEXITCODE -ne 0) { Fail "Không tải được Ollama. Kiểm tra mạng rồi chạy lại." }
    Write-Host "Đang cài Ollama..."
    # Chỉ chờ bộ cài kết thúc (không chờ cửa sổ Ollama mà bộ cài tự mở sau khi cài xong)
    $proc = Start-Process -FilePath $setup -ArgumentList "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/DIR=`"$OllamaDir`"" -PassThru
    $proc.WaitForExit()
    foreach ($i in 1..30) { $found = Find-Ollama; if ($found) { break }; Start-Sleep 2 }
    if (-not $found) { Fail "Cài Ollama chưa thành công." }
} else {
    Write-Host "Ollama đã có sẵn ở $found"
}
$OllamaDir = $found
$ollamaExe = Join-Path $OllamaDir "ollama.exe"
Write-Host "Ollama: $OllamaDir"
# Khởi động lại Ollama để dùng thư mục model trên ổ D
Get-Process -Name "ollama app", "ollama" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$tray = Join-Path $OllamaDir "ollama app.exe"
if (Test-Path $tray) { Start-Process -FilePath $tray } else { Start-Process -FilePath $ollamaExe -ArgumentList "serve" -WindowStyle Hidden }
$ok = $false
foreach ($i in 1..30) {
    try { Invoke-RestMethod "http://127.0.0.1:11434/api/tags" -TimeoutSec 2 | Out-Null; $ok = $true; break } catch { Start-Sleep 2 }
}
if (-not $ok) { Fail "Ollama không khởi động được." }

# ---------------------------------------------------------------- 3. Chọn model + tải model giọng nói
Step 3 "Kiểm tra cấu hình máy, tải model nhận dạng giọng nói (khoảng 2 GB)"
Write-Host "Việc này mất vài phút, vui lòng chờ..."
$exe = Join-Path $AppDir "BienBan.exe"
try {
    $p = Start-Process -FilePath $exe -ArgumentList "--setup" -PassThru -ErrorAction Stop
    $p.WaitForExit()
} catch {
    Write-Host ""
    Write-Host "Windows không cho chạy $exe ($($_.Exception.Message))." -ForegroundColor Yellow
    Write-Host "Thường do phần mềm diệt virus / Smart App Control / chính sách IT chặn app chưa ký số." -ForegroundColor Yellow
    Write-Host "Hãy bấm đúp $exe một lần: nếu hiện 'Windows protected your PC' bấm More info -> Run anyway," -ForegroundColor Yellow
    Write-Host "rồi chạy lại file cài này. Nếu Windows báo bị chặn hẳn, chụp màn hình gửi lại." -ForegroundColor Yellow
    Fail "Không chạy được BienBan.exe"
}
$log = Join-Path $Root "cai_dat.log"
if (Test-Path $log) { Get-Content $log -Encoding UTF8 | Write-Host }
if ($p.ExitCode -ne 0) { Fail "Tải model giọng nói chưa xong (xem $log). Kiểm tra mạng rồi chạy lại." }

# ---------------------------------------------------------------- 4. Model AI (Ollama)
Step 4 "Tải model AI dịch & tóm tắt (khoảng 4.7 GB)"
$models = Get-Content (Join-Path $Root "ollama_models.txt") -Encoding UTF8 | Where-Object { $_.Trim() }
foreach ($m in $models) {
    Write-Host "Đang tải $m ..."
    & $ollamaExe pull $m
    if ($LASTEXITCODE -ne 0) { Fail "Không tải được model $m. Kiểm tra mạng rồi chạy lại (phần đã tải sẽ được giữ)." }
}

# ---------------------------------------------------------------- 5. Lối tắt
Step 5 "Tạo lối tắt trên Desktop"
$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath("Desktop")) "BienBan.lnk"))
$lnk.TargetPath = Join-Path $AppDir "BienBan.exe"
$lnk.WorkingDirectory = $AppDir
$lnk.Save()

Write-Host ""
Write-Host "HOÀN TẤT! Mọi thứ đã nằm trong $Root" -ForegroundColor Green
Write-Host "  - Ứng dụng      : $AppDir"
Write-Host "  - Ollama + model: $OllamaDir, $OllamaModels"
Write-Host "  - Model giọng nói: $(Join-Path $Root 'models')"
Write-Host "  - Cuộc họp      : $(Join-Path $Root 'CuocHop')"
Write-Host "Mở BienBan bằng biểu tượng trên Desktop. Từ giờ app chạy được không cần mạng."
Start-Process -FilePath (Join-Path $AppDir "BienBan.exe")
