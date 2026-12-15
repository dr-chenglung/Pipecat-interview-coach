**中文** | [English](README.en.md)

# AI 模擬面試官(Pipecat + Gemini Live)

在瀏覽器裡,用麥克風跟 AI 面試官「沈經理」進行一場**全中文的即時語音模擬面試**。沈經理是一位有十五年經驗的資深 HR 主管:他會先問你要應徵什麼職位,請你自我介紹,再根據你的回答提問和追問。面試結束後,他會切換成面試教練,給你整體表現的總評和具體建議。

這個專案用 [Pipecat](https://github.com/pipecat-ai/pipecat) 搭建語音對話的流程,用 Google 的 [Gemini Live](https://ai.google.dev/gemini-api/docs/live) 扮演沈經理。Gemini Live 可以直接聽聲音、直接說話,不需要另外接語音轉文字和文字轉語音的服務,所以對話很即時。

![面試進行中:左邊是面試官的機器人動畫,右邊是即時的面試紀錄](docs/images/03-interview.png)

## 特色

- **即時語音對話**:直接用說的,沈經理聽完馬上回應,不用打字。
- **結構化的面試流程**:開場、自我介紹、四到五題(經歷細節題、行為題、情境題),每題會視回答追問。
- **面試中不給評語**:就像真的面試,沈經理在面試中只提問、不評論,維持臨場感。
- **面試後給總評**:先講亮點,再講待改進之處,最後給具體建議,例如用 STAR 方法組織回答。
- **可以插話**:沈經理說話時,你可以直接開口打斷他。開喇叭(不戴耳機)時,也不會被自己的回音打斷。
- **鏡頭(選用)**:開始前可以選擇打開鏡頭,讓沈經理看到你,總評時加上儀態建議。鏡頭預設關閉。
- **面試紀錄**:畫面右邊即時顯示雙方說的話。

## 示範影片

一場完整的模擬面試(約 2 分鐘):開場、自我介紹、追問,最後是總評。面試者的聲音由語音合成產生,沈經理的回答由 Gemini Live 即時產生。

[![觀看示範影片(2 分鐘)](docs/images/video-cover.png)](https://youtu.be/s8g4ObQSX0I)

YouTube:<https://youtu.be/s8g4ObQSX0I>　影片檔:[docs/videos/interview-demo.mp4](docs/videos/interview-demo.mp4)

## 操作畫面

以下畫面來自一場實際的模擬面試。面試者的聲音是用語音合成產生的,應徵的是軟體工程師。

**1. 開始前**:按右上角的「開始面試」,允許瀏覽器使用麥克風。

![開始前的畫面](docs/images/01-home.png)

**2. 開場**:沈經理自我介紹,並詢問你要應徵的職位。

![沈經理開場](docs/images/02-opening.png)

**3. 面試進行中**:你回答之後,沈經理會根據你說的內容追問細節。藍色是你說的話,灰色是沈經理說的話。

![面試進行中](docs/images/03-interview.png)

**4. 總評**:說「我想結束面試」,沈經理會切換成教練,給你亮點、待改進之處和具體建議。

![沈經理的總評](docs/images/04-review.png)

> 面試紀錄裡「我」說的話,是 Gemini 把你的聲音轉成的文字,有時會出現簡體字。這不影響沈經理的理解,他聽的是你的聲音本身。

## 系統架構

![系統架構:瀏覽器、Pipecat 伺服器、Gemini Live](docs/images/architecture.png)

整個系統分成三個部分:

1. **瀏覽器(`client/`)**:收你的聲音和鏡頭畫面,播放沈經理的聲音,顯示機器人動畫和面試紀錄。瀏覽器和伺服器之間用 WebRTC 傳送聲音和畫面。WebRTC 是瀏覽器內建的即時影音傳輸技術,視訊通話也是用它。
2. **Pipecat 伺服器(`server/bot-interviewer.py`)**:Pipecat 是一個用來組裝語音 AI 流程的 Python 框架。伺服器把收到的聲音交給 Silero VAD 判斷你什麼時候開始說話、什麼時候說完,再轉交給 Gemini Live。Silero VAD(Voice Activity Detection,語音活動偵測)是一個判斷「這段聲音是不是人在說話」的小模型。沈經理說話時,伺服器會讓機器人動畫動起來。
3. **Gemini Live(Google 雲端)**:扮演沈經理。它直接聽你的聲音、看你的畫面(有開鏡頭時),直接說出回答。沈經理的個性和面試流程寫在 `bot-interviewer.py` 的 `SYSTEM_INSTRUCTION`。

### 開喇叭時,怎麼避免沈經理被自己的回音打斷?

不戴耳機時,沈經理的聲音會從喇叭傳回麥克風。如果系統把這段回音當成你在說話,沈經理就會說到一半自己停下來。這個專案用兩道關卡擋下回音:

- **瀏覽器的回音消除**:瀏覽器知道自己正在播放什麼聲音,會把它從麥克風的聲音裡扣掉,剩下小聲、失真的殘音。
- **伺服器判斷誰在說話**:我們關掉了 Gemini Live 雲端的說話偵測,改由伺服器上的 Silero VAD 判斷。殘音過不了它的門檻,你清楚地開口說話才算「開始說話」,所以你還是可以隨時插話。

如果你的環境回音特別嚴重,可以在 `server/.env` 設 `ECHO_GUARD=1`,打開回音防護:沈經理說話時不收麥克風的聲音。代價是不能插話,要等他說完。

### 鏡頭

鏡頭預設關閉。要開鏡頭,請在按「開始面試」**之前**按「📷 鏡頭」;面試開始後,畫面右下角會出現你自己的小畫面。以開鏡頭開始的面試,中途可以暫時關掉再打開;沒開鏡頭開始的面試,中途不能再打開。

打開鏡頭後,伺服器大約每秒送一張你的畫面給 Gemini Live。沈經理在面試中不會評論你的外表,總評時可以加上儀態建議,例如眼神有沒有看鏡頭、坐姿是否端正。

為什麼要在開始前決定?沈經理的提示詞是在面試開始時決定的。我們測試時發現,只要提示詞提到鏡頭,就算面試者沒開鏡頭,沈經理有時也會在總評裡說「你有開鏡頭,建議眼神多看鏡頭」。所以伺服器只在面試者選擇開鏡頭時,才在提示詞裡加入鏡頭的說明;沒開鏡頭時,沈經理完全不知道有鏡頭這件事。

**注意:** 打開鏡頭後,你的畫面會傳送到 Google。有畫面的對話比較快到 Gemini Live 的連線時間上限,所以伺服器打開了「對話內容壓縮」:對話太長時,Gemini 會自動精簡比較早的內容,讓連線可以繼續。

## 環境需求

- **Windows**(啟動和停止用的批次檔是 Windows 寫的;其他平台請看下方的手動指令)
- **Python 3.11 以上**,以及 Python 套件管理工具 [**uv**](https://docs.astral.sh/uv/)
- **Node.js 18 以上**
- 一把 **Google Gemini API Key**,可以在 <https://aistudio.google.com/apikey> 申請,免費額度就能使用

## 設定與安裝

1. 把 `server/env.example` 複製成 `server/.env`,填入你的金鑰:

   ```ini
   GOOGLE_API_KEY=你的金鑰
   ```

2. 把 `client/env.example` 複製成 `client/.env`。內容預設指向 `http://localhost:7860/start`,在本機執行不用改。
3. 安裝套件:

   ```powershell
   cd server
   uv sync
   cd ..\client
   npm install
   ```

## 執行

一鍵啟動伺服器和網頁(各開一個視窗):

```powershell
.\start.bat
```

開瀏覽器到 **<http://localhost:5173>**,按「開始面試」,允許麥克風,就可以開始模擬面試。

停止服務:

```powershell
.\stop.bat
```

手動啟動(非 Windows):

```bash
# 視窗 1:伺服器,http://localhost:7860
cd server
uv run bot-interviewer.py

# 視窗 2:網頁,http://localhost:5173
cd client
npm run dev
```

## 目錄結構

```
├── start.bat / stop.bat     # 一鍵啟動、停止伺服器和網頁
├── docs/
│   ├── images/              # README 用的截圖和架構圖
│   ├── superpowers/         # 最初的設計文件與實作計畫
│   └── 面試教練系統規劃書.md  # 後續改版(LiveKit 版)的規劃
├── server/
│   ├── bot-interviewer.py   # 主程式:Pipecat 流程、面試官提示詞、說話偵測、機器人動畫
│   ├── assets/              # 機器人動畫的影格 robot01~025.png
│   ├── env.example          # 環境變數範本
│   └── pyproject.toml
└── client/
    ├── index.html           # 網頁版面
    ├── src/app.js           # 連線、麥克風與鏡頭開關、面試紀錄
    ├── src/config.js        # 連線設定(SmallWebRTC)
    ├── src/style.css        # 商務深藍主題
    └── env.example          # 伺服器網址
```

## 想調整面試官?

- **個性、流程、題型**:改 `server/bot-interviewer.py` 的 `SYSTEM_INSTRUCTION`。
- **聲音**:`voice="Charon"` 可以換成 Aoede、Fenrir、Kore 或 Puck。
- **開場**:`on_client_ready` 裡給模型的第一句指令。
- **停頓多久算說完**:`build_vad_analyzer()` 的 `stop_secs`,預設 0.5 秒。想讓面試者有更多思考時間,可以調長一點。

## 相關專案

- [AI 面試教練(LiveKit 版)](https://github.com/dr-chenglung/ai-interview-coach):這個專案的後續版本,改用 LiveKit 開發,加入入學口試情境、評分報告、錄影重播和鏡頭表現分析。
- [悅來餐廳語音訂位客服](https://github.com/dr-chenglung/Pipecat-restaurant-agent):同樣用 Pipecat 和 Gemini Live 製作,示範語言模型呼叫工具(function calling)完成訂位。

## 致謝與授權

- 本專案以 MIT 授權釋出，詳見 [LICENSE](LICENSE)。
- 程式架構改自 Pipecat 官方範例 [pipecat-examples/simple-chatbot](https://github.com/pipecat-ai/pipecat-examples/tree/main/simple-chatbot)(BSD 2-Clause 授權),機器人動畫影格也來自這個範例；原始授權條款見 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。
- 語音模型:[Google Gemini Live API](https://ai.google.dev/gemini-api/docs/live)。
- 說話偵測:[Silero VAD](https://github.com/snakers4/silero-vad)。

## ⚠️ 安全性提醒

- `server/.env` 裡有你的 API 金鑰,不要放進版本控制。`.gitignore` 已經排除所有 `.env` 檔案。
- 這是一個在本機執行的練習工具,伺服器沒有登入和權限控管。如果要放到網路上給別人使用,請先加上身分驗證,並保護好 API 金鑰。
