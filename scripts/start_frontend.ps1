# scripts/start_frontend.ps1
# Starts the React Vite development server on http://localhost:5173
#
# Run from the project root (in a SECOND PowerShell window):
#   PowerShell -ExecutionPolicy Bypass -File scripts\start_frontend.ps1
#
# Keep this window open while using the application.
# Press Ctrl+C to stop.

Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\craftmen\frontend'

Write-Host ""
Write-Host "======================================================"
Write-Host "  Pothole Detection System — React Frontend"
Write-Host "======================================================"
Write-Host ""
Write-Host "  URL : http://localhost:5173"
Write-Host ""
Write-Host "  Make sure the backend is ALREADY running on"
Write-Host "  http://localhost:8000 before opening the UI."
Write-Host ""
Write-Host "  Map tiles require an internet connection."
Write-Host "  Press Ctrl+C to stop."
Write-Host "======================================================"
Write-Host ""

npm.cmd run dev
