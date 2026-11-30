# AI 模擬面試官 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 Pipecat-live-chatbot 複製為新專案 Pipecat-interview-coach,改造成全中文「模擬面試官」語音應用(提示詞 + 前端主題化),最後啟動供試用。

**Architecture:** 沿用原專案架構(Vite 前端 + Pipecat/Gemini Live 後端、SmallWebRTC transport、port 7860/5173 不變)。只改:後端 system prompt 與開場指令、前端文案/配色、批次檔啟動目標。

**Tech Stack:** Python + Pipecat + Gemini Live(`models/gemini-3.1-flash-live-preview`,voice Charon)、Vanilla JS + Vite。

## Global Constraints

- 原專案 `summer-try\Pipecat-live-chatbot` 一個位元組都不能動。
- 新專案根目錄:`summer-try\Pipecat-interview-coach`。
- Port 沿用 7860(server)/ 5173(client)。
- 模型、pipeline 結構、TalkingAnimation、動畫素材不動。
- 語音輸出:提示詞須要求不輸出特殊符號/markdown(會轉語音)。
- 本專案無自動化測試基礎設施;驗收以實際啟動 + 語音對話為準。

---

### Task 1: 複製專案到新目錄

**Files:**
- Create: `Pipecat-interview-coach\client\`(整份,排除 `node_modules`)
- Create: `Pipecat-interview-coach\server\`(整份,排除 `.venv`、`__pycache__`;`bot-gemini.py` 改名 `bot-interviewer.py`)
- Create: `Pipecat-interview-coach\start.bat`、`stop.bat`、`.gitignore`

- [ ] **Step 1: robocopy 複製 + 改名**

```powershell
$src = 'summer-try\Pipecat-live-chatbot'
$dst = 'summer-try\Pipecat-interview-coach'
robocopy "$src\client" "$dst\client" /E /XD node_modules
robocopy "$src\server" "$dst\server" /E /XD .venv __pycache__
Copy-Item "$src\start.bat","$src\stop.bat","$src\.gitignore" $dst
Rename-Item "$dst\server\bot-gemini.py" 'bot-interviewer.py'
```

(robocopy 結束碼 1 代表成功複製,<8 都算成功。)

- [ ] **Step 2: 確認結構**:`server\bot-interviewer.py`、`server\assets\robot01.png`、`client\src\app.js`、兩個 `.env` 都存在。

### Task 2: 後端提示詞改寫(`server\bot-interviewer.py`)

- [ ] **Step 1: `system_instruction` 換成以下中文面試官提示詞**(單一字串,保留 `voice="Charon"`、模型不變):

角色:沈經理,十多年經驗的資深 HR 主管,專業但友善。流程:開場歡迎並問應徵職位 → 請對方自我介紹 → 依職位與自我介紹出 4~5 題(經歷細節/行為題/情境題混合,每題可追問 1~2 次)→ 面試中不評論 → 題目問完或使用者要求結束時進入總評(亮點、待改進、具體建議如 STAR 法,語氣鼓勵)。輸出規範:台灣中文口語、不用特殊符號/markdown/條列、每次回覆簡短。

- [ ] **Step 2: 開場指令改為**:`"面試者已就座,請開始面試。"`
- [ ] **Step 3: 模組 docstring 更新為模擬面試官說明。**

### Task 3: 批次檔調整

- [ ] `start.bat`:啟動指令 `bot-gemini.py` → `bot-interviewer.py`;視窗標題與文案改為「AI 模擬面試官」。
- [ ] `stop.bat`:文案改名(port 邏輯不動)。

### Task 4: 前端主題化

**Files:** `client\index.html`、`client\src\app.js`、`client\src\config.js`、`client\src\style.css`

- [ ] **index.html**:`lang="zh-Hant"`;`<title>AI 模擬面試官</title>`;header 加標題「AI 模擬面試官」;按鈕/面板文案中文化(面試官畫面、面試紀錄、系統事件、placeholder)。
- [ ] **config.js**:`AVAILABLE_TRANSPORTS = ['smallwebrtc']`(單一 transport 時選單自動隱藏,Windows 上 daily 本來就不能用)。
- [ ] **app.js**:文案中文化 — Connect→「開始面試」、Disconnect→「結束面試」、Mic is On/Off→「麥克風開啟/關閉」、role 標籤 You/Bot→「我」/「沈經理(面試官)」、各 placeholder 中文化。邏輯不動。
- [ ] **style.css**:配色改商務深藍 — 背景 `#0f172a`、面板 `#1e293b`、邊框 `#334155`、主按鈕 `#2563eb`(hover `#1d4ed8`)、結束按鈕維持紅、user 訊息 `#1e40af`、面試官訊息 `#334155`、accent 由綠改藍。版面結構不動。

### Task 5: README 改寫

- [ ] 新寫 `README.md`:專案定位(模擬面試官)、與原專案關係、設定與啟動方式(同原專案)、面試流程說明。

### Task 6: 重建依賴 + 啟動驗收

- [ ] `cd server && uv sync`(成功建出 `.venv`)。
- [ ] `cd client && npm install`(成功建出 `node_modules`)。
- [ ] `python -c "import ast; ast.parse(open('bot-interviewer.py',encoding='utf-8').read())"` 確認語法正確。
- [ ] 執行 `start.bat`,確認 <http://localhost:7860>(server log 正常)與 <http://localhost:5173>(頁面載入、中文主題)都起來。
- [ ] 請使用者開瀏覽器實測一輪面試:開場問職位 → 自我介紹 → 追問 → 說結束後給總評。
