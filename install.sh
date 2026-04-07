#!/bin/bash
set -e

# ─────────────────────────────────────────
# whisper-dictation installer
# ─────────────────────────────────────────

DICTATION_DIR="$HOME/dictation"
SCRIPTS_DIR="$HOME/.local/bin"
AUTOSTART_DIR="$HOME/.config/autostart"
MODEL_DIR="$DICTATION_DIR/model"
MODEL_REPO="Systran/faster-whisper-small"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info()    { echo -e "${GREEN}[INFO]${NC} $1"; }
warning() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error()   { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

echo ""
echo "🎙️  whisper-dictation installer"
echo "================================"
echo ""

# ── System dependencies ──────────────────
info "Installing system dependencies..."
sudo apt update -qq
sudo apt install -y \
    python3-pip python3-venv \
    alsa-utils portaudio19-dev \
    wl-clipboard netcat-openbsd \
    libnotify-bin cmake git \
    build-essential scdoc \
    libsystemd-dev

# ── ydotool ──────────────────────────────
if ! command -v ydotool &>/dev/null || ! command -v ydotoold &>/dev/null; then
    info "Building ydotool from source..."
    TMP=$(mktemp -d)
    git clone https://github.com/ReimuNotMoe/ydotool.git "$TMP/ydotool"
    cd "$TMP/ydotool" && mkdir build && cd build
    cmake .. && make
    sudo make install
    cd "$HOME"
    rm -rf "$TMP"
else
    info "ydotool already installed, skipping."
fi

# ── uinput permissions ───────────────────
info "Setting up uinput permissions..."
sudo modprobe uinput
echo 'KERNEL=="uinput", MODE="0666"' | sudo tee /etc/udev/rules.d/99-uinput.rules > /dev/null
sudo udevadm control --reload-rules
sudo chmod 666 /dev/uinput
sudo usermod -aG input "$USER"

# ── Python venv ──────────────────────────
info "Setting up Python virtual environment..."
mkdir -p "$DICTATION_DIR"
python3 -m venv "$DICTATION_DIR/venv"
source "$DICTATION_DIR/venv/bin/activate"

# ── Python packages ──────────────────────
info "Installing Python packages..."
pip install -q --upgrade pip
pip install -q faster-whisper webrtcvad-wheels pyaudio huggingface-hub

# ── CUDA libraries ───────────────────────
info "Installing CUDA libraries..."
pip install -q nvidia-cublas-cu12 nvidia-cudnn-cu12

info "Installing CUDA libraries system-wide..."
sudo cp -r "$DICTATION_DIR/venv/lib/python3.12/site-packages/nvidia/cublas/lib/"* /usr/local/lib/ 2>/dev/null || true
sudo cp -r "$DICTATION_DIR/venv/lib/python3.12/site-packages/nvidia/cudnn/lib/"* /usr/local/lib/ 2>/dev/null || true
sudo cp -r "$DICTATION_DIR/venv/lib/python3.12/site-packages/nvidia/cuda_nvrtc/lib/"* /usr/local/lib/ 2>/dev/null || true
sudo ldconfig

# ── Download Whisper model ────────────────
info "Downloading Whisper model (~486MB)..."
# Clear proxy that might interfere
unset all_proxy ALL_PROXY http_proxy HTTP_PROXY https_proxy HTTPS_PROXY

python3 - <<PYTHON
import os
for k in ['all_proxy','ALL_PROXY','http_proxy','HTTP_PROXY','https_proxy','HTTPS_PROXY']:
    os.environ.pop(k, None)
from huggingface_hub import snapshot_download
snapshot_download(repo_id="$MODEL_REPO", local_dir="$MODEL_DIR")
print("Model downloaded!")
PYTHON

# ── Copy server script ───────────────────
info "Installing whisper server..."
cp whisper_server.py "$DICTATION_DIR/whisper_server.py"

# ── Install scripts ──────────────────────
info "Installing dictate scripts..."
mkdir -p "$SCRIPTS_DIR"
cp scripts/dictate-start "$SCRIPTS_DIR/dictate-start"
cp scripts/dictate-stop  "$SCRIPTS_DIR/dictate-stop"
chmod +x "$SCRIPTS_DIR/dictate-start"
chmod +x "$SCRIPTS_DIR/dictate-stop"

# Ensure ~/.local/bin is in PATH
if ! grep -q '.local/bin' "$HOME/.bashrc"; then
    echo 'export PATH=$PATH:$HOME/.local/bin' >> "$HOME/.bashrc"
fi

# ── Autostart entries ────────────────────
info "Setting up autostart..."
mkdir -p "$AUTOSTART_DIR"
cp autostart/whisper-server.desktop "$AUTOSTART_DIR/whisper-server.desktop"
cp autostart/ydotoold.desktop        "$AUTOSTART_DIR/ydotoold.desktop"

# ── Done ─────────────────────────────────
echo ""
echo -e "${GREEN}✅ Installation complete!${NC}"
echo ""
echo "Next steps:"
echo "  1. Set up hotkeys in Settings → Keyboard → Custom Shortcuts:"
echo "       'dictate-start'  →  Super+Z"
echo "       'dictate-stop'   →  Super+X"
echo "  2. Reboot your machine"
echo "  3. Press Super+Z, speak, press Super+X"
echo ""
