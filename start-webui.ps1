$root = "C:\Users\g0922\OneDrive\Desktop\stock-strategies-only"
$web  = Join-Path $root "web"

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root'; uv run uvicorn api.main:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$web'; npm run dev"

Start-Sleep -Seconds 3
Start-Process "http://localhost:3000"