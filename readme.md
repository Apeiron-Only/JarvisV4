# ⚙️ JarvisV4
### The Ultimate Cross-Platform Personal AI Assistant — By Apeiron_Only

A real-time voice AI that can hear, see, understand, and fully control your computer — on any OS. Supports Windows, macOS, and Linux. Built on the Gemini Live API for native audio streaming, delivering zero subscriptions and total digital autonomy.

---

## ✨ Overview

JarvisV4 represents the absolute peak of personal AI assistants. It is not just a software or a simple chatbot—it is a direct extension of your digital life. 

Engineered entirely from the ground up to eliminate all friction points common in traditional assistants: the awkward silence while thinking, double-responses, and delayed interrupts have been completely eradicated. JarvisV4 operates with near-zero latency, executing complex computer controls and high-level autonomous tasks naturally through voice or keyboard.

---

## 🚀 Capabilities

### Core Features
| Feature | Description |
|---|---|
| 🎙️ Real-time Voice | Ultra-low latency conversation in any language via Gemini Live API. |
| 🖥️ Full System Control | Launch apps, adjust volume/brightness, manage WiFi, trigger shortcuts, and execute power commands—all by voice. |
| 🧩 Autonomous Agent | High-level planning and execution for complex multi-step goals via advanced agent mode. |
| 👁️ Visual Awareness | Real-time screen capture and webcam vision piped directly into your main Gemini session. |
| 🧠 Persistent Memory | Deeply remembers projects, preferences, and personal context across separate sessions. |
| ⌨️ Hybrid Input | Seamlessly switch between keyboard typing and voice commands on the fly. |
| 🌅 Morning Briefing | On first boot: greets you, reads the time, fetches live news headlines, and checks weather conditions. |
| 🔔 Proactive Check-ins | After 15 minutes of silence, Jarvis checks your context and offers genuine utility based on AI decision-making. |
| 📊 Hardware Monitoring | Continuous CPU, RAM, GPU, and temperature telemetry with localized voice alerts when thresholds are breached. |
| 🌤️ Live Weather Report | Real-time weather data for your specific city, personalized from system memory. |
| 🔍 Multi-Mode Web Search | Specialized `news` / `research` / `price` / `compare` / `search` modes using Gemini Grounded search with DDG fallback. |
| ⏰ Smart Reminders | OS-native scheduled notifications (Windows Task Scheduler / macOS LaunchAgent / Linux systemd). |
| ✈️ Flight Finder | Live flight price tracking and availability lookup. |
| 🎮 Game Updater | Automatically checks and triggers game updates on demand. |
| 📂 File Processor | Directly read, summarize, and answer highly specific questions about local files. |
| 💻 Code Helper | Inline code review, active debugging, and multi-language code generation. |
| 🌐 Browser Control | Open URLs, navigate multiple tabs, and fully interact with web pages by voice. |
| 📨 Send Message | Compose and send messages through integrated communication apps. |
| 🎬 YouTube Control | Search, play, pause, and control YouTube playback dynamically via voice. |
| 🧑‍💻 Silent Language Memory | Automatically detects your spoken language on first use and adapts all future sessions seamlessly. |

---

## 🆕 What's New in V4

### ✋ Instant Interrupt — ESC or Button
Press **Escape** or click the `INTERRUPT` button to cut Jarvis off mid-sentence. Audio is split into tiny ~50 ms chunks (2400 bytes each) so the interrupt fires instantly, draining the audio queue and resuming listening mode in under 100 ms.

### 👁️ Immediate Vision Acknowledgment
When asking Jarvis to analyze your screen or camera, it no longer goes silent. The tool immediately responds with a natural phrase ("Looking at your screen now, sir" / "Ekrana bakıyorum efendim") while the image capture runs in the background.

### 📰 Parallel News Search
News queries now run **Gemini Grounded Search and DuckDuckGo news simultaneously** in two daemon threads. Whichever delivers a valid result first wins, drastically reducing news fetch times.

### 🌐 Language-Aware Address — Never Mixed
The system prompt now strictly enforces language boundaries: **Turkish → efendim**, **English → sir**. No more mixed or out-of-context addressing mid-sentence.

### 🪟 Zero Terminal Windows
A custom subprocess patch at startup sets `CREATE_NO_WINDOW` on every child process launched by the app. No PowerShell or CMD windows will flash on your screen—ever.

### 🔄 Session State Isolation
All transient vision and interrupt flags are fully isolated and reset whenever a new Gemini session connects, ensuring Jarvis never gets stuck in a broken state after a crash or network drop.

---

## ⚡ Quick Start

```bash
# Clone the repository
git clone [https://github.com/Apeiron-Only/JarvisV4.git](https://github.com/Apeiron-Only/JarvisV4.git)

# Navigate into the project folder
cd JarvisV4

# Install standard dependencies
pip install -r requirements.txt

# Launch the ultimate assistant
python main.py
