# 🎙️ whisper-dictation

> Offline, GPU-accelerated, system-wide voice dictation for Linux (Ubuntu/GNOME Wayland).  
> Speak → text appears in any app. No cloud. No subscriptions. Fully private.

---

## ✨ Features

- 🔒 **100% offline** — all processing on your machine
- ⚡ **GPU accelerated** — runs on NVIDIA CUDA (falls back to CPU)
- 🎯 **VAD (Voice Activity Detection)** — detects speech start/end automatically, never cuts mid-sentence
- 🖥️ **System-wide** — works in any app: browser, terminal, editor, chat
- ⌨️ **Hotkey triggered** — `Super+Z` to start, `Super+X` to stop
- 📋 **Auto-types** transcribed text via ydotool

![Typing Demo](screenshots/typing_demo.png)

---

## 🖥️ Requirements

- Ubuntu 24.04+ (tested on 24.04)
- GNOME on Wayland
- NVIDIA GPU with CUDA 12+ (optional but recommended)
- Python 3.12+
- 500MB disk space for the Whisper model

---

## 📦 Installation

### 1. Clone the repo

```bash
git clone https://github.com/mahmoud0x01/live_speech_to_input_linux.git
cd live_speech_to_input_linux
```

### 2. Run the installer

```bash
chmod +x install.sh
./install.sh
```

The installer will:
- Install system dependencies
- Create a Python virtual environment
- Install Python packages
- Download the Whisper `small` model (~486MB)
- Install CUDA libraries system-wide
- Set up autostart entries
- Install hotkey scripts

### 3. Set up hotkeys

Go to **Settings → Keyboard → View and Customize Shortcuts → Custom Shortcuts** and add:

![Shortcut Setup](screenshots/shortcut_setup.png)

| Name | Command | Hotkey |
|------|---------|--------|
| Dictate Start | `dictate-start` | `Super+Z` |
| Dictate Stop | `dictate-stop` | `Super+X` |

### 4. Reboot

```bash
reboot
```

After reboot, the Whisper server starts automatically in the background.

---

## 🚀 Usage

1. Click into any text field (browser, terminal, editor, chat...)
2. Press `Super+Z` — you'll see a 🎤 notification
3. Speak naturally — text is typed word by word as you speak
4. Press `Super+X` to stop

---

## 🗂️ Project Structure

```
whisper-dictation/
├── README.md
├── install.sh                  # One-shot installer
├── whisper_server.py           # Persistent GPU transcription server
├── scripts/
│   ├── dictate-start           # Start streaming dictation
│   └── dictate-stop            # Stop dictation
└── autostart/
    ├── whisper-server.desktop  # GNOME autostart for whisper server
    └── ydotoold.desktop        # GNOME autostart for ydotool daemon
```

---

## ⚙️ Configuration

Edit `whisper_server.py` to change:

| Option | Default | Description |
|--------|---------|-------------|
| `model` | `small` | Whisper model size: `tiny`, `base`, `small`, `medium`, `large` |
| `device` | `cuda` | `cuda` or `cpu` |
| `compute_type` | `int8_float16` | `float16`, `int8_float16`, `int8` |
| `language` | `en` | Force language or `None` for auto-detect |
| `PADDING_DURATION_MS` | `600` | Silence duration before end of speech (ms) |

---

## 🔧 Manual Setup (without installer)

See [MANUAL.md](MANUAL.md) for step-by-step manual installation.

---

## 🐛 Troubleshooting

**Whisper server not starting:**
```bash
cd ~/dictation && source venv/bin/activate && python3 whisper_server.py
```

**Microphone not found:**
```bash
arecord -l
```

**ydotool not typing:**
```bash
ydotoold &
YDOTOOL_SOCKET=/run/user/1000/.ydotool_socket ydotool type "test"
```

**CUDA library not found:**
```bash
ldconfig -p | grep cublas
sudo ldconfig
```

---

## 📋 Dependencies

| Package | Purpose |
|---------|---------|
| `faster-whisper` | Speech recognition |
| `webrtcvad-wheels` | Voice activity detection |
| `pyaudio` | Audio capture |
| `wl-clipboard` | Wayland clipboard |
| `ydotool` | Simulate keyboard input on Wayland |
| `netcat-openbsd` | Unix socket communication |
| `portaudio19-dev` | Audio I/O library |

---

## 📄 License

MIT — do whatever you want with it.

---

## 🙏 Credits

- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) — CTranslate2-based Whisper
- [OpenAI Whisper](https://github.com/openai/whisper) — the model
- [webrtcvad](https://github.com/wiseman/py-webrtcvad) — voice activity detection
- [ydotool](https://github.com/ReimuNotMoe/ydotool) — Wayland input simulation
