# scripts/start_backend.ps1
# Starts the FastAPI backend server on http://localhost:8000
#
# Run from the project root:
#   PowerShell -ExecutionPolicy Bypass -File scripts\start_backend.ps1
#
# Keep this window open while using the application.
# Press Ctrl+C to stop.

Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\craftmen'

Write-Host ""
Write-Host "======================================================"
Write-Host "  Pothole Detection System — FastAPI Backend"
Write-Host "======================================================"
Write-Host ""
Write-Host "  URL       : http://localhost:8000"
Write-Host "  Swagger   : http://localhost:8000/docs"
Write-Host "  Health    : http://localhost:8000/api/health"
Write-Host ""
Write-Host "  The YOLO model loads at startup (may take 20-30 s)."
Write-Host "  Wait for 'Model loaded and warmed up.' before uploading."
Write-Host ""
Write-Host "  Press Ctrl+C to stop."
Write-Host "======================================================"
Write-Host ""

.\.venv\Scripts\uvicorn.exe backend.main:app --host 127.0.0.1 --port 8000 --reload
