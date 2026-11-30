@echo off
setlocal
chcp 65001 >nul
rem ============================================================
rem  AI 模擬面試官 - 一鍵啟動 server + client
rem  各自開一個新視窗執行，關掉視窗即停止該服務
rem ============================================================

set "ROOT=%~dp0"

echo.
echo [1/2] 啟動 server (Pipecat / Gemini Live)  -^> http://localhost:7860
start "Interview Coach Server" cmd /k "cd /d "%ROOT%server" && set "PYTHONUTF8=1" && uv run bot-interviewer.py"

echo [2/2] 啟動 client (Vite)                    -^> http://localhost:5173
start "Interview Coach Client" cmd /k "cd /d "%ROOT%client" && npm run dev"

echo.
echo 兩個服務已在各自的視窗啟動。
echo   - 前端網頁：http://localhost:5173
echo   - 後端 API：http://localhost:7860
echo 要停止服務，直接關掉對應的視窗即可。
echo.
endlocal
