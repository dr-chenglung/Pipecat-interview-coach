[中文](README.md) | **English**

# AI Mock Interviewer (Pipecat + Gemini Live)

Practice a **live voice job interview in Mandarin Chinese** in your web browser. The AI interviewer, "Manager Shen" (沈經理), is a senior HR manager with fifteen years of experience. He asks which job you are applying for, asks you to introduce yourself, and then asks questions based on your answers. When the interview ends, he becomes your interview coach and gives you feedback and clear suggestions.

The voice pipeline is built with [Pipecat](https://github.com/pipecat-ai/pipecat). Manager Shen is played by Google [Gemini Live](https://ai.google.dev/gemini-api/docs/live). Gemini Live listens to audio and speaks directly, so we do not need separate speech-to-text and text-to-speech services, and the conversation feels fast.

![During the interview: the interviewer's robot animation on the left, the live interview record on the right](docs/images/03-interview.png)

## Features

- **Live voice conversation**: you just talk. Manager Shen answers right after you finish.
- **A structured interview**: opening, self-introduction, then four to five questions (questions about your experience, behavioral questions, and situational questions). He asks follow-up questions based on your answers.
- **No comments during the interview**: like a real interview, Manager Shen only asks questions. He does not judge your answers until the end.
- **Feedback at the end**: first your strengths, then what to improve, then clear suggestions, for example how to use the STAR method.
- **You can interrupt**: you can start talking while Manager Shen is speaking. With speakers on (no headphones), his own voice from the speakers does not interrupt him.
- **Camera (optional)**: before you start, you can choose to turn on your camera so Manager Shen can see you. Then the final feedback can include advice on your body language. The camera is off by default.
- **Interview record**: the right side of the page shows what both of you said.

## Demo video

A full mock interview (about 2 minutes): opening, self-introduction, follow-up questions, and the final feedback. The candidate's voice was made with speech synthesis. Manager Shen's answers are generated live by Gemini Live.

[![Watch the demo video (2 min)](docs/images/video-cover.png)](https://youtu.be/s8g4ObQSX0I)

YouTube: <https://youtu.be/s8g4ObQSX0I> · Video file: [docs/videos/interview-demo.mp4](docs/videos/interview-demo.mp4)

## Screenshots

These screenshots come from a real mock interview. The candidate's voice was made with speech synthesis. The candidate applies for a software engineer job.

**1. Before you start**: click "開始面試" (Start interview) at the top right, and allow the browser to use your microphone.

![Before the interview](docs/images/01-home.png)

**2. Opening**: Manager Shen introduces himself and asks which job you are applying for.

![Manager Shen opens the interview](docs/images/02-opening.png)

**3. During the interview**: after you answer, Manager Shen asks about the details of what you said. Blue boxes are your words. Grey boxes are Manager Shen's words.

![During the interview](docs/images/03-interview.png)

**4. Final feedback**: say "我想結束面試" (I want to end the interview). Manager Shen becomes your coach and gives strengths, things to improve, and suggestions.

![Manager Shen's final feedback](docs/images/04-review.png)

> Your words in the record are Gemini's transcript of your voice, so they sometimes appear in Simplified Chinese. This does not affect Manager Shen, because he listens to your voice itself.

## Architecture

![Architecture: browser, Pipecat server, Gemini Live](docs/images/architecture.png)

The system has three parts:

1. **Browser (`client/`)**: records your voice and (optionally) your camera, plays Manager Shen's voice, and shows the robot animation and the interview record. The browser and the server send audio and video to each other with WebRTC. WebRTC is the real-time audio and video technology built into web browsers; video call apps use it too.
2. **Pipecat server (`server/bot-interviewer.py`)**: Pipecat is a Python framework for building voice AI pipelines. The server gives your audio to Silero VAD, which decides when you start and stop talking, and then passes the audio to Gemini Live. Silero VAD (Voice Activity Detection) is a small model that decides whether a piece of sound is a person talking. When Manager Shen speaks, the server moves the robot animation.
3. **Gemini Live (Google cloud)**: plays Manager Shen. It hears your voice, sees your camera image (if the camera is on), and speaks its answer directly. His personality and the interview steps are in `SYSTEM_INSTRUCTION` in `bot-interviewer.py`.

### With speakers on, how do we stop Manager Shen from interrupting himself?

Without headphones, Manager Shen's voice goes from the speakers back into the microphone. This is called an echo. If the system thinks the echo is you talking, Manager Shen stops in the middle of a sentence. This project uses two steps to block the echo:

- **The browser's echo cancellation**: the browser knows what sound it is playing, so it removes that sound from the microphone input. Only a quiet, distorted part of the echo is left.
- **The server decides who is talking**: we turned off Gemini Live's own speech detection in the cloud. Silero VAD on our server decides instead. The quiet echo does not pass its threshold. Only clear speech from you counts as "started talking", so you can still interrupt at any time.

If the echo is very strong in your setup, set `ECHO_GUARD=1` in `server/.env`. Then the server ignores the microphone while Manager Shen is speaking. The cost is that you cannot interrupt him; you must wait until he finishes.

### Camera

The camera is off by default. To use it, click "📷 鏡頭" (Camera) **before** you click "開始面試" (Start interview). When the interview starts, a small image of yourself appears at the bottom right. If you started with the camera on, you can turn it off and on again during the interview. If you started with the camera off, you cannot turn it on later.

With the camera on, the server sends about one image per second to Gemini Live. Manager Shen does not comment on how you look during the interview. In the final feedback he can give body language advice, for example whether you look at the camera and whether you sit up straight.

Why must you choose before you start? Manager Shen's instructions (the prompt) are set when the interview starts. In our tests, if the prompt mentioned the camera at all, Manager Shen sometimes said "you have your camera on, so look at the camera more" even when the camera was off. So the server adds the camera instructions only when you choose the camera. With the camera off, Manager Shen does not know that a camera exists.

**Note:** with the camera on, your image is sent to Google. A session with video reaches the Gemini Live session time limit sooner, so the server turns on "context window compression": when the conversation gets long, Gemini shortens the older parts so the session can continue.

## Requirements

- **Windows** (the start and stop batch files are for Windows; for other systems, see the manual commands below)
- **Python 3.11 or later**, and the Python package manager [**uv**](https://docs.astral.sh/uv/)
- **Node.js 18 or later**
- A **Google Gemini API key** from <https://aistudio.google.com/apikey> (the free tier is enough)

## Setup

1. Copy `server/env.example` to `server/.env`, and add your key:

   ```ini
   GOOGLE_API_KEY=your-key
   ```

2. Copy `client/env.example` to `client/.env`. It points to `http://localhost:7860/start` by default, so you do not need to change it on your own computer.
3. Install the packages:

   ```powershell
   cd server
   uv sync
   cd ..\client
   npm install
   ```

## Run

Start the server and the web page with one command (each opens its own window):

```powershell
.\start.bat
```

Open **<http://localhost:5173>** in your browser, click "開始面試" (Start interview), and allow the microphone.

Stop everything:

```powershell
.\stop.bat
```

Manual start (not Windows):

```bash
# Window 1: server, http://localhost:7860
cd server
uv run bot-interviewer.py

# Window 2: web page, http://localhost:5173
cd client
npm run dev
```

## Folder structure

```
├── start.bat / stop.bat     # start and stop the server and the web page
├── docs/
│   ├── images/              # screenshots and the architecture diagram
│   ├── superpowers/         # the first design document and plan
│   └── 面試教練系統規劃書.md  # plan for the next version (LiveKit), in Chinese
├── server/
│   ├── bot-interviewer.py   # main program: pipeline, interviewer prompt, speech detection, animation
│   ├── assets/              # robot animation frames robot01~025.png
│   ├── env.example          # template for environment variables
│   └── pyproject.toml
└── client/
    ├── index.html           # page layout
    ├── src/app.js           # connection, microphone and camera buttons, interview record
    ├── src/config.js        # connection settings (SmallWebRTC)
    ├── src/style.css        # dark blue business theme
    └── env.example          # server address
```

## How to change the interviewer

- **Personality, steps, question types**: edit `SYSTEM_INSTRUCTION` in `server/bot-interviewer.py`.
- **Voice**: `voice="Charon"` can be changed to Aoede, Fenrir, Kore, or Puck.
- **Opening**: the first instruction to the model is in `on_client_ready`.
- **How long a pause ends your turn**: `stop_secs` in `build_vad_analyzer()`, 0.5 seconds by default. Make it longer to give the candidate more time to think.

## Related projects

- [AI Interview Coach (LiveKit version)](https://github.com/dr-chenglung/ai-interview-coach): the next version of this project. It is built with LiveKit and adds a university admission interview, scoring reports, video replay, and camera-based body language analysis.
- [Yuelai Restaurant Voice Booking Agent](https://github.com/dr-chenglung/Pipecat-restaurant-agent): also built with Pipecat and Gemini Live. It shows how a language model calls tools (function calling) to make bookings.

## Credits and license

- This project is released under the MIT License. See [LICENSE](LICENSE).
- The code structure comes from the Pipecat example [pipecat-examples/simple-chatbot](https://github.com/pipecat-ai/pipecat-examples/tree/main/simple-chatbot) (BSD 2-Clause license). The robot animation frames also come from this example. The original license is in [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
- Voice model: [Google Gemini Live API](https://ai.google.dev/gemini-api/docs/live).
- Speech detection: [Silero VAD](https://github.com/snakers4/silero-vad).

## ⚠️ Security notes

- `server/.env` contains your API key. Do not put it in version control. `.gitignore` already excludes all `.env` files.
- This is a practice tool that runs on your own computer. The server has no login or access control. If you put it on the internet for other people, add authentication first and protect your API key.
