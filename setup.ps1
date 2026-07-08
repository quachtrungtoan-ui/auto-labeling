Write-Host "=== Setting up Auto-Labeling Environment ===" -ForegroundColor Green

# Create virtual env
if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate
& .\venv\Scripts\Activate.ps1

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Install dependencies
Write-Host "Installing dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt

Write-Host "=== Setup complete! ===" -ForegroundColor Green
Write-Host "Run: .\venv\Scripts\Activate.ps1 to activate" -ForegroundColor Cyan
