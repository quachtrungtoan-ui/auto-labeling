# Start all services for auto-labeling project
Write-Host "=== Starting Auto-Labeling Services ===" -ForegroundColor Green

$BASE_DIR = Get-Location
$VENV_PY = Join-Path $BASE_DIR "venv" "Scripts" "python.exe"

# 1. Start Flask GUI (Form Template Configurator)
Write-Host "[1/3] Starting Form Template GUI on :5000..." -ForegroundColor Yellow
$gui_proc = Start-Process -NoNewWindow -FilePath $VENV_PY -ArgumentList "-u", (Join-Path $BASE_DIR "template_config" "app.py") -PassThru
Start-Sleep -Seconds 2

# 2. Start Label Studio
Write-Host "[2/3] Starting Label Studio on :8080..." -ForegroundColor Yellow
$ls_proc = Start-Process -NoNewWindow -FilePath $VENV_PY -ArgumentList "-m", "label_studio", "start", "--port", "8080" -PassThru
Start-Sleep -Seconds 3

# 3. Start ML Backend
Write-Host "[3/3] Starting ML Backend on :9090..." -ForegroundColor Yellow
$ml_proc = Start-Process -NoNewWindow -FilePath $VENV_PY -ArgumentList "-u", (Join-Path $BASE_DIR "ml_backend" "_wsgi.py") -PassThru
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "=== All services running ===" -ForegroundColor Green
Write-Host "  Form GUI:     http://localhost:5000" -ForegroundColor Cyan
Write-Host "  Label Studio: http://localhost:8080" -ForegroundColor Cyan
Write-Host "  ML Backend:   http://localhost:9090" -ForegroundColor Cyan
Write-Host ""
Write-Host "To stop: Stop-Process -Id $($gui_proc.Id), $($ls_proc.Id), $($ml_proc.Id)" -ForegroundColor Gray

Write-Host "`nPress Ctrl+C to stop all services..." -ForegroundColor Yellow

# Wait for any process to exit
Wait-Process -InputObject $gui_proc, $ls_proc, $ml_proc
