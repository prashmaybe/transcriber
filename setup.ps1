# Audio/Video Transcriber Setup Script

Write-Host "Setting up Audio/Video Transcriber..." -ForegroundColor Green

# Check if Python is installed
try {
    $pythonVersion = python --version 2>$null
    Write-Host "Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "Python not found. Please install Python 3.8 or higher." -ForegroundColor Red
    exit 1
}

# Check if FFmpeg is installed
try {
    $ffmpegVersion = ffmpeg -version 2>$null | Select-Object -First 1
    Write-Host "FFmpeg found" -ForegroundColor Green
} catch {
    Write-Host "FFmpeg not found. Please install FFmpeg:" -ForegroundColor Yellow
    Write-Host "1. Download from https://ffmpeg.org/download.html" -ForegroundColor Yellow
    Write-Host "2. Extract and add to PATH" -ForegroundColor Yellow
    Write-Host "3. Or use winget: winget install ffmpeg" -ForegroundColor Yellow
}

# Create virtual environment
Write-Host "Creating virtual environment..." -ForegroundColor Blue
python -m venv venv

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Blue
.\venv\Scripts\Activate

# Install dependencies
Write-Host "Installing dependencies..." -ForegroundColor Blue
pip install -r requirements.txt

Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "To run the application:" -ForegroundColor Cyan
Write-Host "1. Activate virtual environment: .\venv\Scripts\Activate" -ForegroundColor White
Write-Host "2. Run the app: python app.py" -ForegroundColor White
Write-Host "3. Open browser: http://localhost:5000" -ForegroundColor White
