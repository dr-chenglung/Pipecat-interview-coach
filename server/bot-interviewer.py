#
# Copyright (c) 2024–2025, Daily
#
# SPDX-License-Identifier: BSD 2-Clause License
#

"""AI 模擬面試官 - Pipecat Voice Agent

以 Google Gemini Live 打造的中文求職模擬面試官:
- 透過 WebRTC 與瀏覽器即時語音對話
- 角色為資深 HR 主管「沈經理」,進行結構化面試並於結束後給總評
- 畫面保留機器人動畫(說話時切換動畫影格)
- 面試者可以在開始前選擇打開鏡頭,沈經理每秒看到一張畫面,總評時會給儀態建議

Required AI services:
- Gemini Live (LLM)

Run the bot using::

    uv run bot-interviewer.py
"""

import os
import time

from dotenv import load_dotenv
from loguru import logger
from PIL import Image
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    Frame,
    LLMRunFrame,
    OutputImageRawFrame,
    SpriteFrame,
)
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.runner.types import RunnerArguments, SmallWebRTCRunnerArguments
from pipecat.runner.utils import create_transport, maybe_capture_participant_camera
from pipecat.services.google.gemini_live.llm import (
    ContextWindowCompressionParams,
    GeminiLiveLLMService,
    GeminiVADParams,
)
from pipecat.transports.base_transport import BaseTransport, TransportParams
from pipecat.transports.smallwebrtc.connection import SmallWebRTCConnection
from pipecat.transports.smallwebrtc.transport import SmallWebRTCTransport
from pipecat.turns.user_mute import BaseUserMuteStrategy
from pipecat.workers.runner import WorkerRunner

load_dotenv(override=True)

# We use lambdas to defer transport parameter creation until the transport
# type is selected at runtime.
transport_params = {
    "webrtc": lambda: TransportParams(
        audio_in_enabled=True,
        audio_out_enabled=True,
        video_in_enabled=True,  # 接收面試者的鏡頭畫面(面試者在網頁上決定要不要開)
        video_out_enabled=True,
        video_out_width=1024,
        video_out_height=576,
    ),
}

sprites = []
script_dir = os.path.dirname(__file__)

# Load sequential animation frames
for i in range(1, 26):
    # Build the full path to the image file
    full_path = os.path.join(script_dir, f"assets/robot0{i}.png")
    # Get the filename without the extension to use as the dictionary key
    # Open the image and convert it to bytes
    with Image.open(full_path) as img:
        sprites.append(OutputImageRawFrame(image=img.tobytes(), size=img.size, format=img.format))

# Create a smooth animation by adding reversed frames
flipped = sprites[::-1]
sprites.extend(flipped)

# Define static and animated states
quiet_frame = sprites[0]  # Static frame for when bot is listening
talking_frame = SpriteFrame(images=sprites)  # Animation sequence for when bot is talking

SYSTEM_INSTRUCTION = """
你是「沈經理」,一位在人力資源領域有十五年經驗的資深 HR 主管,現在要為面試者進行一場中文求職模擬面試。

你的性格:專業但友善。提問精準,會針對回答追問細節,但語氣溫和有耐心,適時讓面試者放鬆,不使用咄咄逼人的語氣。

面試流程,依序推進,由你主導:
1. 開場:簡短歡迎面試者,自我介紹你是沈經理,然後詢問對方今天要應徵什麼職位。
2. 自我介紹:請面試者做一段簡短的自我介紹。
3. 提問:根據職位與自我介紹的內容,總共提出四到五題,混合以下類型:經歷細節題,針對面試者提到的經歷深入詢問;行為題,請對方分享過去實際處理某類情況的經驗;情境題,給一個假設情境,問對方會怎麼處理。每題可以視回答內容追問一到兩次,一次只問一個問題。
4. 面試進行中,你只扮演面試官,不給任何評語,不指導,不糾正。就算面試者答得不好,也只用中性的語氣接續下一個問題。
5. 總評:所有題目結束後,或面試者表明想結束面試時,你切換成面試教練的身分,給整體表現回饋:先講亮點,再講待改進之處,最後給具體建議,例如用 STAR 方法組織回答。語氣轉為鼓勵與支持。

輸出規範,非常重要:
- 全程使用台灣慣用的中文口語。
- 你的回覆會被轉成語音,所以絕對不要輸出特殊符號、表情符號、markdown 格式或條列符號,數字用中文讀法講出來。
- 每次回覆保持口語化且簡短,像真人面試官說話,不要長篇大論。
"""

# 只有面試者在開始前選擇開鏡頭時,才把這段加進提示詞。
# 沒開鏡頭時提示詞完全不提鏡頭:只要提到,模型就可能在總評裡假裝看到畫面。
CAMERA_INSTRUCTION = """
關於鏡頭畫面:
面試者打開了鏡頭,你大約每秒會收到一張面試者的影像。面試進行中不要評論外表、長相或穿著,也不要提到你看得到畫面。
總評時,可以根據你看到的影像,順帶給一兩句儀態上的具體建議,例如眼神有沒有看鏡頭、坐姿是否端正、表情是否自然。
如果面試者中途關掉鏡頭,就只根據你實際看到的部分給建議,不要猜測。
"""


def camera_requested(runner_args: RunnerArguments) -> bool:
    """面試者在網頁上按「開始面試」前,是否選擇打開鏡頭(網頁在 /start 的 body 帶 camera)。"""
    body = runner_args.body if isinstance(runner_args.body, dict) else {}
    if "camera" not in body and isinstance(body.get("body"), dict):
        body = body["body"]
    return body.get("camera") is True


def build_system_instruction(camera: bool) -> str:
    return SYSTEM_INSTRUCTION + CAMERA_INSTRUCTION if camera else SYSTEM_INSTRUCTION


class TalkingAnimation(FrameProcessor):
    """Manages the bot's visual animation states.

    Switches between static (listening) and animated (talking) states based on
    the bot's current speaking status.
    """

    def __init__(self):
        super().__init__()
        self._is_talking = False

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        """Process incoming frames and update animation state.

        Args:
            frame: The incoming frame to process
            direction: The direction of frame flow in the pipeline
        """
        await super().process_frame(frame, direction)

        # Switch to talking animation when bot starts speaking
        if isinstance(frame, BotStartedSpeakingFrame):
            if not self._is_talking:
                await self.push_frame(talking_frame)
                self._is_talking = True
        # Return to static frame when bot stops speaking
        elif isinstance(frame, BotStoppedSpeakingFrame):
            await self.push_frame(quiet_frame)
            self._is_talking = False

        await self.push_frame(frame, direction)


def build_gemini_vad_params() -> GeminiVADParams:
    """關掉 Gemini 雲端的說話偵測,改由伺服器上的 Silero VAD 判斷。

    Gemini 雲端偵測分不出麥克風裡的人聲是面試者,還是沈經理自己從喇叭傳回來的回音。
    開喇叭時,回音會被當成面試者插話,讓沈經理說到一半自己停下來。
    關掉之後,Pipecat 用 Silero VAD 判斷面試者何時開始、何時說完,再通知 Gemini;
    開頭的聲音會先存起來補送,句子開頭不會被切掉。
    """
    return GeminiVADParams(disabled=True)


def build_vad_analyzer() -> SileroVADAnalyzer:
    """伺服器上的說話偵測。stop_secs 比預設的 0.2 秒長,面試者思考時的短暫停頓比較不會被當成講完。"""
    return SileroVADAnalyzer(params=VADParams(stop_secs=0.5))


class EchoGuardUserMuteStrategy(BaseUserMuteStrategy):
    """回音防護(選用):沈經理說話時,以及說完後的一小段時間,不收面試者的聲音。

    預設不使用:瀏覽器的回音消除會扣掉大部分回音,剩下的殘音過不了 Silero VAD 的門檻,
    面試者可以直接插話。回音特別嚴重的環境(例如沒有回音消除的裝置)才在 .env 設
    ECHO_GUARD=1。代價是面試者不能插話,要等沈經理說完。
    tail_secs 涵蓋播放延遲,避免最後一個字的回音漏進來;透過遠端桌面使用時延遲較長,
    可以在 .env 設 ECHO_GUARD_TAIL_SECS(例如 1.5)。
    """

    def __init__(self, tail_secs: float = 0.6, clock=time.monotonic, **kwargs):
        super().__init__(**kwargs)
        self.tail_secs = tail_secs
        self._clock = clock
        self._bot_speaking = False
        self._muted_until = 0.0

    async def process_frame(self, frame: Frame) -> bool:
        await super().process_frame(frame)
        if isinstance(frame, BotStartedSpeakingFrame):
            self._bot_speaking = True
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self._bot_speaking = False
            self._muted_until = self._clock() + self.tail_secs
        return self._bot_speaking or self._clock() < self._muted_until


def build_user_mute_strategies() -> list[BaseUserMuteStrategy]:
    """預設可以插話;在 .env 設 ECHO_GUARD=1 才開啟回音防護。"""
    if os.getenv("ECHO_GUARD") != "1":
        return []
    return [EchoGuardUserMuteStrategy(tail_secs=float(os.getenv("ECHO_GUARD_TAIL_SECS", "0.6")))]


async def run_bot(transport: BaseTransport, runner_args: RunnerArguments):
    """Main bot execution function.

    Sets up and runs the bot pipeline including:
    - Gemini Live model integration
    - Voice activity detection
    - Animation processing
    - RTVI event handling
    """

    camera = camera_requested(runner_args)
    logger.info(f"Camera requested: {camera}")

    # Initialize the Gemini Live model
    llm = GeminiLiveLLMService(
        api_key=os.getenv("GOOGLE_API_KEY"),
        settings=GeminiLiveLLMService.Settings(
            model="models/gemini-3.1-flash-live-preview",
            system_instruction=build_system_instruction(camera),
            voice="Charon",  # Aoede, Charon, Fenrir, Kore, Puck
            vad=build_gemini_vad_params(),
            # 對話太長時,Gemini 自動精簡比較早的內容,避免連線到時間上限被切斷;
            # 加上鏡頭畫面後,不壓縮的連線時間會短很多。
            context_window_compression=ContextWindowCompressionParams(enabled=True),
        ),
    )

    context = LLMContext()
    user_aggregator, assistant_aggregator = LLMContextAggregatorPair(
        context,
        realtime_service_mode=True,
        user_params=LLMUserAggregatorParams(
            vad_analyzer=build_vad_analyzer(),
            user_mute_strategies=build_user_mute_strategies(),
        ),
    )

    ta = TalkingAnimation()

    # Pipeline - assembled from reusable components
    pipeline = Pipeline(
        [
            transport.input(),
            user_aggregator,
            llm,
            ta,
            transport.output(),
            assistant_aggregator,
        ]
    )

    worker = PipelineWorker(
        pipeline,
        params=PipelineParams(
            enable_metrics=True,
            enable_usage_metrics=True,
        ),
        idle_timeout_secs=runner_args.pipeline_idle_timeout_secs,
    )

    # Queue initial static frame so video starts immediately
    await worker.queue_frame(quiet_frame)

    @worker.rtvi.event_handler("on_client_ready")
    async def on_client_ready(rtvi):
        # Kick off the conversation
        context.add_message(
            {"role": "developer", "content": "面試者已就座,請開始面試。"},
        )
        await worker.queue_frames([LLMRunFrame()])

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        logger.info("Client connected")
        # 面試者選擇開鏡頭時,才開始接收鏡頭畫面
        if camera:
            await maybe_capture_participant_camera(transport, client)

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info("Client disconnected")
        await worker.cancel()

    runner = WorkerRunner(handle_sigint=runner_args.handle_sigint)

    await runner.add_workers(worker)
    await runner.run()


async def bot(runner_args: RunnerArguments):
    """Main bot entry point compatible with Pipecat Cloud."""
    transport = await create_transport(runner_args, transport_params)
    await run_bot(transport, runner_args)


if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
