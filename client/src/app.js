import { PipecatClient, RTVIEvent } from '@pipecat-ai/client-js';
import {
  AVAILABLE_TRANSPORTS,
  DEFAULT_TRANSPORT,
  TRANSPORT_CONFIG,
  createTransport,
} from './config';

class VoiceChatClient {
  constructor() {
    this.client = null;
    this.transportType = DEFAULT_TRANSPORT;
    this.isConnected = false;
    // 面試者在「開始面試」前選的鏡頭設定;伺服器依這個決定要不要告訴沈經理有畫面
    this.cameraChosen = false;
    this.interviewWithCamera = false;

    this.setupDOM();
    this.setupEventListeners();
    this.addEvent('initialized', 'Client initialized');
  }

  setupDOM() {
    this.transportSelect = document.getElementById('transport-select');
    this.connectBtn = document.getElementById('connect-btn');
    this.micBtn = document.getElementById('mic-btn');
    this.micStatus = document.getElementById('mic-status');
    this.camBtn = document.getElementById('cam-btn');
    this.camStatus = document.getElementById('cam-status');
    this.selfView = document.getElementById('self-view');
    this.selfVideo = document.getElementById('self-video');
    this.conversationLog = document.getElementById('conversation-log');
    this.eventsLog = document.getElementById('events-log');
    this.botVideoContainer = document.getElementById('bot-video-container');

    // Populate transport selector with available transports
    this.transportSelect.innerHTML = '';
    AVAILABLE_TRANSPORTS.forEach((transport) => {
      const option = document.createElement('option');
      option.value = transport;
      option.textContent =
        transport.charAt(0).toUpperCase() + transport.slice(1);
      if (transport === 'smallwebrtc') {
        option.textContent = 'SmallWebRTC';
      } else if (transport === 'daily') {
        option.textContent = 'Daily';
      }
      this.transportSelect.appendChild(option);
    });

    // Hide transport selector if only one transport
    if (AVAILABLE_TRANSPORTS.length === 1) {
      this.transportSelect.parentElement.style.display = 'none';
    }

    // Add placeholder message
    this.addConversationMessage(
      '按「開始面試」並允許麥克風權限,沈經理就會開始面試',
      'placeholder',
    );
  }

  setupEventListeners() {
    this.transportSelect.addEventListener('change', (e) => {
      this.transportType = e.target.value;
      this.addEvent('transport-changed', this.transportType);
    });

    this.connectBtn.addEventListener('click', () => {
      if (this.isConnected) {
        this.disconnect();
      } else {
        this.connect();
      }
    });

    this.micBtn.addEventListener('click', () => {
      if (this.client) {
        const newState = !this.client.isMicEnabled;
        this.client.enableMic(newState);
        this.updateMicButton(newState);
      }
    });

    // 鏡頭開關:預設關閉。開始前按,是選擇這場面試要不要開鏡頭;
    // 以開鏡頭開始的面試,進行中可以暫時關掉、再打開。
    this.camBtn.addEventListener('click', () => {
      if (!this.isConnected) {
        this.cameraChosen = !this.cameraChosen;
        this.setCamLabel(this.cameraChosen);
        this.addEvent('camera', this.cameraChosen ? 'Camera will be on' : 'Camera will be off');
      } else if (this.client && this.interviewWithCamera) {
        const newState = !this.client.isCamEnabled;
        this.client.enableCam(newState);
        this.updateCamButton(newState);
        this.addEvent('camera', newState ? 'Camera on' : 'Camera off');
      }
    });
  }

  async connect() {
    try {
      this.addEvent('connecting', `Using ${this.transportType} transport`);

      // Create transport using config
      const transport = await createTransport(this.transportType);

      // Create client
      this.client = new PipecatClient({
        transport,
        enableMic: true,
        enableCam: this.cameraChosen,
        callbacks: {
          onConnected: () => {
            this.onConnected();
          },
          onDisconnected: () => {
            this.onDisconnected();
          },
          onTransportStateChanged: (state) => {
            this.addEvent('transport-state', state);
          },
          onBotReady: () => {
            this.addEvent('bot-ready', 'Bot is ready to talk');
          },
          onUserTranscript: (data) => {
            if (data.final) {
              this.addConversationMessage(this.tidyTranscript(data.text), 'user');
            }
          },
          onBotTranscript: (data) => {
            this.addConversationMessage(this.tidyTranscript(data.text), 'bot');
          },
          onError: (error) => {
            this.addEvent('error', error.message);
          },
        },
      });

      // Setup audio
      this.setupAudio();

      // Start bot and connect using config
      // 把鏡頭的選擇一起送給伺服器(伺服器在 runner_args.body 讀到 camera)
      this.interviewWithCamera = this.cameraChosen;
      const baseParams = TRANSPORT_CONFIG[this.transportType];
      const connectParams = {
        ...baseParams,
        requestData: {
          ...baseParams.requestData,
          body: { camera: this.cameraChosen },
        },
      };
      await this.client.startBotAndConnect(connectParams);
    } catch (error) {
      this.addEvent('error', error.message);
      console.error('Connection error:', error);
    }
  }

  async disconnect() {
    if (this.client) {
      await this.client.disconnect();
    }
  }

  setupAudio() {
    this.client.on(RTVIEvent.TrackStarted, (track, participant) => {
      if (participant?.local) {
        if (track.kind === 'video') {
          this.showSelfView(track);
        }
      } else {
        if (track.kind === 'audio') {
          this.addEvent('track-started', 'Bot audio track');
          const audio = document.createElement('audio');
          audio.autoplay = true;
          audio.srcObject = new MediaStream([track]);
          document.body.appendChild(audio);
        } else if (track.kind === 'video') {
          this.addEvent('track-started', 'Bot video track');
          this.setupVideoTrack(track);
        }
      }
    });

    this.client.on(RTVIEvent.TrackStopped, (track, participant) => {
      if (participant?.local && track.kind === 'video') {
        this.hideSelfView();
      }
      if (!participant?.local && track.kind === 'video') {
        this.addEvent('track-stopped', 'Bot video track');
        this.clearVideoTrack();
      }
    });
  }

  /**
   * Set up a video track for display
   */
  setupVideoTrack(track) {
    // Check if we're already displaying this track
    const existingVideo = this.botVideoContainer.querySelector('video');
    if (existingVideo?.srcObject) {
      const oldTrack = existingVideo.srcObject.getVideoTracks()[0];
      if (oldTrack?.id === track.id) return;
    }

    // Clear placeholder and any existing video
    this.botVideoContainer.innerHTML = '';

    // Create video element
    const videoEl = document.createElement('video');
    videoEl.autoplay = true;
    videoEl.playsInline = true;
    videoEl.muted = true;

    // Create a new MediaStream with the track and set it as the video source
    videoEl.srcObject = new MediaStream([track]);
    this.botVideoContainer.appendChild(videoEl);
  }

  /**
   * Clear the video track and show placeholder
   */
  clearVideoTrack() {
    const video = this.botVideoContainer.querySelector('video');
    if (video?.srcObject) {
      video.srcObject.getTracks().forEach((track) => track.stop());
      video.srcObject = null;
    }
    this.botVideoContainer.innerHTML = `
      <div class="video-placeholder">
        <span>按「開始面試」後,面試官會出現在這裡</span>
      </div>
    `;
  }

  /** 顯示自己的鏡頭畫面,讓面試者知道沈經理看到什麼 */
  showSelfView(track) {
    this.selfVideo.srcObject = new MediaStream([track]);
    this.selfView.hidden = false;
  }

  hideSelfView() {
    this.selfVideo.srcObject = null;
    this.selfView.hidden = true;
  }

  onConnected() {
    this.isConnected = true;
    this.connectBtn.textContent = '結束面試';
    this.connectBtn.classList.add('disconnect');
    this.micBtn.disabled = false;
    // 沒開鏡頭開始的面試,進行中不能再打開(沈經理不知道會有畫面)
    this.camBtn.disabled = !this.interviewWithCamera;
    this.transportSelect.disabled = true;
    this.updateMicButton(this.client.isMicEnabled);
    this.updateCamButton(this.client.isCamEnabled);
    this.addEvent('connected', 'Successfully connected to bot');

    // Clear placeholder
    if (this.conversationLog.querySelector('.placeholder')) {
      this.conversationLog.innerHTML = '';
    }
  }

  onDisconnected() {
    this.isConnected = false;
    this.connectBtn.textContent = '開始面試';
    this.connectBtn.classList.remove('disconnect');
    this.micBtn.disabled = true;
    this.camBtn.disabled = false;
    this.transportSelect.disabled = false;
    this.updateMicButton(false);
    this.setCamLabel(this.cameraChosen);
    this.hideSelfView();
    this.clearVideoTrack();
    this.addEvent('disconnected', 'Disconnected from bot');
  }

  updateMicButton(enabled) {
    this.micStatus.textContent = enabled ? '麥克風開啟' : '麥克風關閉';
    this.micBtn.style.backgroundColor = enabled ? '#2563eb' : '#1e293b';
  }

  setCamLabel(enabled) {
    this.camStatus.textContent = enabled ? '鏡頭開啟' : '鏡頭關閉';
    this.camBtn.style.backgroundColor = enabled ? '#2563eb' : '#1e293b';
  }

  updateCamButton(enabled) {
    this.setCamLabel(enabled);
    if (enabled) {
      // 開鏡頭時,TrackStarted 不一定會再觸發(例如第二次打開),直接從 client 取軌道
      const track = this.client?.tracks()?.local?.video;
      if (track) this.showSelfView(track);
    } else {
      this.hideSelfView();
    }
  }

  /**
   * Gemini 的語音轉文字常在中文字之間加空白(例如「我 叫 林 雅 婷」),
   * 這裡把中文字與中文標點之間的空白拿掉,英文單字之間的空白保留。
   */
  tidyTranscript(text) {
    // 中文字、中文標點,以及夾在中文裡的半形標點
    return text
      .replace(
        /([\u3000-\u303f\u3400-\u9fff\uff00-\uffef,.!?;:])\s+(?=[\u3000-\u303f\u3400-\u9fff\uff00-\uffef,.!?;:])/g,
        '$1',
      )
      .trim();
  }

  addConversationMessage(text, role) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `conversation-message ${role}`;

    if (role === 'placeholder') {
      messageDiv.textContent = text;
    } else {
      const roleSpan = document.createElement('div');
      roleSpan.className = 'role';
      roleSpan.textContent = role === 'user' ? '我' : '沈經理(面試官)';

      const textDiv = document.createElement('div');
      textDiv.textContent = text;

      messageDiv.appendChild(roleSpan);
      messageDiv.appendChild(textDiv);
    }

    this.conversationLog.appendChild(messageDiv);
    this.conversationLog.scrollTop = this.conversationLog.scrollHeight;
  }

  addEvent(eventName, data) {
    const eventDiv = document.createElement('div');
    eventDiv.className = 'event-entry';

    const timestamp = new Date().toLocaleTimeString();
    const timestampSpan = document.createElement('span');
    timestampSpan.className = 'timestamp';
    timestampSpan.textContent = timestamp;

    const nameSpan = document.createElement('span');
    nameSpan.className = 'event-name';
    nameSpan.textContent = eventName;

    const dataSpan = document.createElement('span');
    dataSpan.className = 'event-data';
    dataSpan.textContent =
      typeof data === 'string' ? data : JSON.stringify(data);

    eventDiv.appendChild(timestampSpan);
    eventDiv.appendChild(nameSpan);
    eventDiv.appendChild(dataSpan);

    this.eventsLog.appendChild(eventDiv);
    this.eventsLog.scrollTop = this.eventsLog.scrollHeight;
  }
}

// Initialize when DOM is loaded
window.addEventListener('DOMContentLoaded', () => {
  new VoiceChatClient();
});
