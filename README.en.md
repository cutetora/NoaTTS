[![Release](https://img.shields.io/github/v/release/cutetora/NoaTTS?color=ff69b4)](https://github.com/cutetora/NoaTTS/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/cutetora/NoaTTS/total?color=success)](https://github.com/cutetora/NoaTTS/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows-0078D6)](#)
[![Engine](https://img.shields.io/badge/engine-Irodori--TTS%20v5-8A2BE2)](#)
<div align="left">
  <img src="https://count.getloli.com/get/@cutetora-noatts?theme=moebooru" alt="visitors" height="32">
</div>

[日本語](README.md) | **English** | [中文](README.zh.md)

# NoaTTS

### A Windows app that lets you use Irodori-TTS with no Python and no commands.
> 🙏 The speech synthesis model is [**Irodori-TTS**](https://github.com/Aratako/Irodori-TTS) v5 (by Aratako).
> **NoaTTS is an app that makes it "easy to use."**

**A local Japanese TTS that lets your characters speak in the voice you choose.** Type some text, and it reads it aloud in the voice you created.
**Everything runs entirely on your own PC** (the generated audio is never sent anywhere).
The tricky settings? The mascot "Noa" walks you through them right on screen.

<p align="center"><img src="assets/mascot.png" alt="Mascot Noa" height="150"></p>

> ✅ **30-second "can I use it?" check**: Does your PC have an **NVIDIA (GeForce / RTX) graphics card** (6GB+ VRAM)?
> If it does, it'll most likely run. If it doesn't (e.g. only the integrated graphics of a laptop), it unfortunately won't work.
> **Windows** is recommended for the OS. **An internet connection is only needed for the first-time setup** (it runs offline after that).

<a id="whats-new"></a>

## 🆕 What's new

| Version | Highlights |
|---|---|
| **v2.0.3** | **Fewer misreadings in short openings** (text up to 60 characters is now read in one go by default) / choose the reading mode in the Settings tab |
| **v2.0.2** | New **Script page**: build a script line by line while listening, and change the delivery partway through a line (it replaces the batch generation tab) / voice creation reorganized into 3 tabs / **5 bundled voices** / a ready-made prompt that lets AI assistants speak / free up VRAM from the Settings tab |
| **v2.0.1** | The tray now notifies you if read-aloud stops while starting up. Fixed `NoaTTS.exe` in a development folder launching with an old Python |
| **v2.0.0** | **Runs on Irodori-TTS v5 alone.** Read-aloud is faster (about 1 s per sentence), and voice design also uses v5. Qwen3-TTS, Irodori v3 and Lightweight mode have been removed ([details](#irodori-v5) · [notes on updating from v1](#upgrade-v2)) |
| **v1.4.2** | README refresh (this section and the Design → Clone card guide) |
| **v1.4.1** | **Update in place with the installer.** You can update while the app is running; your voices, settings and reading-dictionary edits are kept |
| **v1.4.0** | **Save a designed voice straight as a clone card** ([guide](#design-to-clone)) / **voice cleanup with a trash bin** / unified read-aloud API options |

See [CHANGELOG.md](CHANGELOG.md) and [Releases](https://github.com/cutetora/NoaTTS/releases) for details.

> **How to update**
> - **Installer version**: just run the new `NoaTTS-Setup.exe` (the app may stay running). Your voices and settings are kept.
> - **Portable ZIP version**: quit the app and **extract over** your current folder. Your voices and settings are kept. If you have added entries to the reading dictionary (`conf/reading_dict.json`), back it up first (it is overwritten).
>   **Do not extract v2 over a v1 folder** (see the notes below).

<a id="upgrade-v2"></a>

> **⚠️ Updating from v1 to v2.0.0**
> - The bundled Python has changed from 3.11 to 3.12. **On the first launch, the libraries (about 4GB) and the model (about 4.5GB) are installed again.**
> - **Installer version**: just run `NoaTTS-Setup.exe`; it removes the old Python automatically and reinstalls.
> - **ZIP version**: **extract to a new folder**, then copy `voices\` and `conf\settings.json` (and `conf\reading_dict.json` if you added entries) from the old folder. Extracting over the old folder mixes in old libraries and the app will not start.
> - **Voices made with Voice Design are read using the card's sample audio (`sample.wav`) as the reference.** Recreate designed voices that have no sample audio in Voice Studio (cloned voices work as they are).
> - Voices made with Qwen3-TTS "Custom voice" lose their speaker setting and sound different on every read. Recreate them by cloning if you need them.
> - The models downloaded by v1 (Irodori v3 and Qwen3) are no longer used. If you want the disk space back, delete `models--Aratako--Irodori-TTS-500M-v3`, `models--Aratako--Irodori-TTS-600M-v3-VoiceDesign`, `models--Qwen--*` and `models--kizuna-intelligence--*` from the Hugging Face cache (by default `%USERPROFILE%\.cache\huggingface\hub`).

## 🔊 Hear it first (audio samples · click to play)

🎀 **Noa** — a bright, cheerful support character (press ▶)

https://github.com/user-attachments/assets/a0c556e4-ef7d-4d99-a997-6905e4ffd74f

| Sample | Description |
|---|---|
| 🎀 **Female · standard** | [Noa's voice](assets/screenshots/samples/01_standard_noa.mp3?raw=1) — a bright, cheerful support character |
| 🧭 **Male · standard** | ["man" voice](assets/screenshots/samples/01_standard_male_man.mp3?raw=1) — a lively, sardonic adventurer type |
| 😊 **Emotion (same voice!)** | [stifled chuckle](assets/screenshots/samples/02_emotion_warai.mp3?raw=1) · [anger](assets/screenshots/samples/03_emotion_okori.mp3?raw=1) · [crying](assets/screenshots/samples/04_emotion_naki.mp3?raw=1) · [trembling voice](assets/screenshots/samples/05_emotion_furue.mp3?raw=1) |
| 🎭 **Voice cloning** | [original voice (Before)](assets/screenshots/samples/clone_before_tsukuyomi.mp3?raw=1) → [cloned voice (After)](assets/screenshots/samples/clone_after_1.mp3?raw=1) — reproduce a voice from a few seconds of audio |

> 📌 The reference audio for cloning uses "Tsukuyomi-chan's sample voice" (included for the purpose of introducing the software).
> 　Material used: Tsukuyomi-chan's sample voice <https://tyc.rei-yumesaki.net/material/voice/sample-voice/>

## What it can do

### 🎨 Create the voice you want (2 ways)
| Method | Who it's for | Ease |
|---|---|---|
| **Voice cloning** | You want to reproduce a voice from **3–10 seconds of audio** you already have | ★★★ |
| **Voice Design** | You want to create the voice qualities you want from a written "voice description" | ★★ (currently recommended) |

> Voices you create are saved as "voice cards" and can be switched anytime.
> (See the [License](#license) for notes on commercial use and cloning.)
>
> 🛠 Features that help you create: even if the reference audio has BGM, **BGM removal (Demucs)** extracts the vocals / for a saved voice, you can pick a delivery via a **5-seed search** and **audition it with joy/anger/sorrow/fun** to check how the emotion rides.

![Voice Studio](assets/screenshots/voice-studio.png)

> Tune a saved voice (speed, delivery and more) and preview it under 保存した声を調整 (Adjust a saved voice).
> ![Voice tuning](assets/screenshots/voice-tuning.png)

<a id="design-to-clone"></a>

### Save a designed voice to fix it

Voice Design builds a voice from a text description, but **the voice drifts a little every time you generate**.
Pick a sample you like and save it: the card uses that audio as its reference, so the voice does not waver on any line.

```mermaid
flowchart LR
  A["1. Write the voice description<br/>(Voice Design)"] --> B["2. Generate 5 samples<br/>(different seeds)"]
  B --> C["3. Pick it with この声にする"]
  C --> F["4. Pick a delivery (seed)"]
  F --> D["5. この声を保存 (Save this voice)"]
  D --> E["Done: a card with a fixed voice"]
```

**How** (Voice Studio → ボイス作成 → 説明から作る（デザイン）, "Create from a description". The app's screen is in Japanese; the original labels are shown in parentheses)

1. Write the voice description. The test sentence can stay short.
2. Set the number of samples to **5** and press the generate button (サンプル生成). Listen to the samples (each with a different `seed=…`) and pick the one closest to what you imagined. Rough-sounding voices are regenerated automatically (up to 3 times per sample); if one stays rough, it is marked "⚠ ザラザラかも" (may sound rough). If every sample is marked, change the wording of the description. The mark next to each sample's name (◎ きれい = clean / △ 少しザラつくかも = may sound slightly rough / ⚠ ザラザラかも = may sound rough) is a guide to how clean the audio is; the check is automatic and can be wrong, so if a sample sounds fine to you, just use it. **The reference copies the roughness of the voice you pick**, so choosing a clean sample is the shortest way to a clean voice.
3. Press **"Use this voice" (この声にする)** next to that sample.
4. Under ② お手本にする音声を決める (choose the reference audio), decide what the card imitates. If the sample is 3–10 seconds, keep サンプルのまま (use the sample as is). If it is short, press **"Remake the reference" (お手本を作り直す)**: three references are made, each reading a sentence of about 7 seconds in that voice. Listen and choose one with これにする (use this).
5. Under ③ 言い方を選ぶ（seed） (pick a delivery), press **"Read it 5 ways" (5 通り読ませる)**. The voice reads the sentence five times with different seeds, the same way the saved card will read. Choose the delivery you like with これにする. If you skip this, the card keeps the seed the reference was made with.
6. Enter a name (名前) and press **"Save this voice" (この声を保存)**. Then 保存した声を調整する (adjust the saved voice) opens the tuning tab with that voice selected.

**What goes into the card**

| What you made | In the card |
|---|---|
| Audio of the chosen reference (or sample) | Reference audio (leading/trailing silence is trimmed) |
| The sentence used to make it | Transcript of the reference audio |
| The seed of the delivery you picked (or, if you skipped that, the seed the reference was made with) | The card's seed |
| The voice description | The card's description (shown in the script page's voice list when ひとこと説明 is empty) |

v5 uses the reference audio as is, so the card is ready for read-aloud right after saving.

**Notes**
- Aim for a reference of **3–10 seconds**. Outside that range you get a warning (the card is still saved). Change the length of the reference sentence (お手本の文) and make it again.
- A delivery you heard under 5 通り読ませる is exactly what the saved card produces for the same sentence. A seed fixes the delivery of one sentence; other sentences are delivered differently.
- The reference imitates the sample, so its voice differs slightly from the original sample.
- Once you have settled on a voice, do not lengthen the test sentence and regenerate from the description: even with the same seed it can become a different voice. Make a reference instead.
- If a voice with the same name exists, saving stops and asks. Tick "overwrite the voice of the same name" (同じ名前の声に上書きする) and press again to replace it. If saving fails, the original card is restored, and the tick is cleared after every save.
- Up to v2.0.1 there were two save buttons, キャラカード保存 and クローンカードとして保存. They are now this single save. Cards made before still work, both kinds.
- The **reference audio** decides the voice quality. The clone's seed only fixes the intonation jitter, so carrying over the seed does not by itself decide the timbre.

You can also do it by hand: download the sample, put it into "Reference audio" (参照音声) on the 音声から作る（クローン） tab ("Create from audio"), then "Generate clone" (クローン生成) → "Save this voice" (この声を保存).

### 🥺 Add emotion
Just **press a delivery button** such as "crying", "whispering" or "quiet anger" to **change the delivery while the voice stays the same** ([delivery](#emotion-emoji)). Each button inserts a Japanese sentence describing how the voice sounds, so you can also write your own.
Crying, anger, a stifled chuckle, whispering, fast talking, and more. Give your characters' lines real expression.

### 📄 Turn a script into audio, listening line by line
Paste text or load a **CSV/Excel script**, choose a voice for each role, and **generate everything at once**. Redo only the lines you don't like.

![Script page](assets/screenshots/script-page.png)

> You can also switch to a spreadsheet-like table (表). See [Script page](#script).
> ![Script page, table view](assets/screenshots/script-sheet.png)

### 🔔 Make your voice a resident "read-aloud assistant"
It stays resident in the system tray and reads aloud the moment you send it text. Handy for things like task-completion notifications.
Other apps and scripts can call it too (**[OpenAI TTS API compatible](#http-api)** · fully local / no API key required · for advanced users).

![Read-aloud settings](assets/screenshots/tts-settings.png)

> Test read-aloud, the delivery buttons, and API usage are all on this screen.
> ![Test read-aloud and API](assets/screenshots/tts-api.png)

<a id="ai"></a>

### 🤖 Let Claude, GPT and other AIs speak
Paste the text below into your AI and it will **read the key point of each reply aloud in the voice you selected**. Handy for hearing when a task is done.

1. Keep NoaTTS running in the tray.
2. Copy the text below and send it to your AI (you can also copy it from "🤖 AI連携" in the tray's right-click menu or the "AI連携" tab in Voice Studio). It is in Japanese because NoaTTS speaks Japanese; AIs understand it as it is.
3. If the AI asks for permission to run a command, check that it goes to `127.0.0.1` (your own PC) and allow it.
4. When you hear 「つながりました」 ("connected"), you are done.

```text
あなたの返事を、このパソコンの読み上げソフト NoaTTS で声に出してください。

【いつ】返事を書き終える直前に 1 回だけ。作業が終わった時、失敗した時、私に質問がある時は必ず読み上げる。
【何を】要点だけを、話し言葉の日本語で 1〜2 文（60 字くらいまで）。コード・URL・ファイル名・記号は入れない。パスワードや個人情報は読み上げない。
【どうやって】使えるほうのコマンドを 1 つ実行する。「読み上げる文」の所だけ書き換える。

PowerShell の場合:
Invoke-RestMethod -Uri 'http://127.0.0.1:7870/say' -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes((@{text='読み上げる文'} | ConvertTo-Json)))

Git Bash の場合:
curl -s -X POST http://127.0.0.1:7870/say --data-binary @- <<'EOF'
読み上げる文
EOF

【話し方】変えたい時だけ、PowerShell の @{ } の中に caption='明るく弾んだ声で、楽しそうに話している。' のように、声の様子を文で足す（; で区切る）。
【つながらない時】ok が true なら成功。失敗したら何度も試さず、文字の返事だけを続けて「NoaTTS につながらない」と 1 回だけ書く。NoaTTS を勝手に起動・停止しない。

まず「つながりました」と読み上げて、聞こえたかを私に聞いてください。
```

| AI | Works? | Where to save the text so it always speaks |
|---|---|---|
| Claude Code | Yes | `CLAUDE.md` |
| Codex (GPT) | Yes | `AGENTS.md` |
| Gemini CLI | Yes | `GEMINI.md` |
| Cursor and other AIs that can run commands on your PC | Yes | Their own rules settings |
| ChatGPT / Claude / Gemini in a browser or on a phone | No | They cannot reach NoaTTS on your PC |

> 💡 Codex may run with network access blocked. If it does not speak, allow it to send to `127.0.0.1:7870`.
> Apps that let you choose the OpenAI API for speech can simply [change the base URL](#http-api) instead.

<a id="irodori-v5"></a>

### ⚡ Irodori-TTS v5 (v2.0.0+)
Both read-aloud and Voice Studio generate with [Irodori-TTS](https://github.com/Aratako/Irodori-TTS) v5.

- **Fast** — read-aloud uses the official fast model [Irodori-TTS-v5-Small-MF](https://huggingface.co/Aratako/Irodori-TTS-v5-Small-MF). One sentence took 0.7–1.1 s (measured on an RTX 5090).
- **One shared model** — generation in Voice Studio (cloning, previews, tuning and scripts) is handled by the read-aloud daemon. It uses the same model, so VRAM does not grow. In exchange, **the daemon must be running when you use Voice Studio too** (launching from the tray starts both).
- **Voice Design** — only when designing a voice from a description, the original model [Irodori-TTS-v5-Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small) is loaded (the fast model cannot read voice descriptions). The first time takes about a minute (≈4.5 GB download plus loading), and it uses about 4.5 GB of extra VRAM while in use. It is unloaded automatically 3 minutes after its last use.
- **Reading designed voices** — the fast model reads a designed voice using the card's sample audio (`sample.wav`) as the reference. Designed voices without a sample cannot be read.
- **Delivery** — a Japanese sentence describing how the voice sounds (Style caption) changes the delivery. v5 does not use emojis for control, so NoaTTS removes emotion emojis from the text and passes a similar sentence instead ([delivery](#emotion-emoji)).
- Japanese only. v5 audio carries the upstream default watermark (SilentCipher).

---

<a id="use-cases"></a>

## Use cases and tips

### What you can use it for

| Use | How |
|---|---|
| **Hear AI replies and "task done" messages** | [Just paste a text into your AI](#ai). You know it is done without watching the screen |
| **Know when a long job ends** (video export, build, download...) | Add [one read-aloud line](#http-api) at the end of your script |
| **Narration for videos** | In the "台本" (script) tab of Voice Studio, listen line by line and redo only the lines you don't like |
| **Placeholder voices for games and audio dramas** | Write a file name for each line in an Excel script and export everything from the [script page](#script) |
| **Proofread your own writing** | Paste it into "テスト読み上げ" (test read) in the tray's "読み上げ設定" (settings) and listen. Awkward sentences and typos stand out |
| **Create a voice for an original character** | Get ideas with "🎲 説明を作る" in Voice Design, then [save it to fix the voice](#design-to-clone) |
| **Replace the voice of apps that use OpenAI's speech API** | [Point the app at NoaTTS](#http-api) (only for apps that let you change the base URL) |

### Tips

- **Save the voice you like to fix it.** A voice made from a description differs each time. Once saved, the card reads from that audio, so every line uses the same voice.
- **Use a 3-10 second reference with one speaker.** The less music, noise and echo, the closer the result.
- **Start with the delivery buttons.** Press "囁く" (whisper), "静かな怒り" (quiet anger) and so on, then add your own words only where needed.
- **Fix misreadings with hiragana or the reading dictionary.** Put names you use often in `conf/reading_dict.json`.
- **If short openings such as 「え、本当か？」 come out garbled, check that 読み方 (reading mode) in the 設定 (Settings) tab is 読み間違いを減らす (fewer misreadings).** The other choice, メモリを節約 (save memory), uses about 0.7GB less VRAM while reading but garbles short openings more often.
- **Offload the model before gaming or image generation.** Free the VRAM from the tray and bring the model back when you need it. The 設定 (settings) tab of Voice Studio can unload just the models without stopping the read-aloud daemon.

### What might be possible

> These are ideas. **We have not tested them, so they may not work.** Some need other software or your own code.

- **Reading out stream comments** — send comments to the read-aloud API from a tool that can fetch them
- **A voice for your own AI character** — read a chat AI's replies in a different voice per character
- **Conversations between AIs** — give several AIs different voices and let them talk
- **Speaking in voice chat or VR** — route the audio to a microphone input with a virtual audio device
- **Spoken reminders and sensor alerts** — announce times and events from Task Scheduler or home automation tools
- **Listening material for study** — turn sentences or questions you want to learn into audio in bulk

If you find a fun use, please tell us in [Issues](https://github.com/cutetora/NoaTTS/issues).

> ⚠️ Get permission before imitating a real person's voice. Check the license section before publishing or commercial use.

---

## Technical highlights

- **TTS engine** — [Irodori-TTS](https://github.com/Aratako/Irodori-TTS) v5 (the fast MF model for read-aloud, the original model for Voice Design)
- **VRAM-resident daemon** — after the initial load, it reads aloud with no wait (about 4.3GB). Voice Studio uses the same model
- **Model offloading** — free up VRAM with "💤 モデル退避" (offload model) in the tray. Makes it easy to take turns with heavy apps like image generation or games The 設定 tab unloads only the models while the daemon keeps running (they are loaded again the next time they are needed)
- **Three input paths** — HTTP API / file watching / Windows named pipe

---

## System requirements

> Windows recommended (the development and testing environment). The named pipe path is Windows-only, but **the HTTP API / file-watching paths are designed to work on Mac / Linux too** (since v1.1.0 · untested on Mac/Linux). An NVIDIA GPU with CUDA is assumed for the GPU (CPU-only operation is not practical).

**Minimum spec** (reading aloud and creating voices by cloning)
→ Windows 10/11 (64-bit) / NVIDIA GPU with **6GB VRAM** (about 4.3GB in actual use, about 4.6GB while starting up) / 8GB RAM / 20GB free SSD space

**Recommended spec** (also using Voice Design)
→ Windows 11 / NVIDIA RTX-series GPU with **10GB+ VRAM** (about 4.3GB for read-aloud + about 4.5GB while Voice Design is in use) / 16GB+ RAM / 30GB+ free SSD space

| Item | Minimum | Recommended |
|---|---|---|
| OS | Windows 10 / 11 (64-bit) | Windows 11 (64-bit) |
| GPU | NVIDIA (CUDA-enabled) / 6GB+ VRAM | NVIDIA RTX series / 10GB+ VRAM |
| Driver | NVIDIA driver supporting CUDA 12.6 or later | Latest NVIDIA driver (RTX 50 series requires CUDA 12.8 or later) |
| Memory (RAM) | 8GB | 16GB+ |
| Storage | 20GB+ free SSD | 30GB+ free SSD |
| Python | 3.12 | 3.12 |
| PyTorch | CUDA build of torch 2.10.x | Verified: torch 2.10.0+cu128 / CUDA 12.8 |

> ⚠️ **Measured VRAM** (peak used by PyTorch; the CUDA runtime takes a few hundred MB on top)
>
> | Usage | VRAM |
> |---|---|
> | Reading aloud (including cloning, previews and scripts in Voice Studio) | **about 4.3GB** (about 4.6GB while starting up) |
> | + while Voice Design is in use (original model) | + about 4.5GB (unloaded automatically after 3 minutes unused) |
> | + during the [listening check](#script) (Whisper) | + about 2.2GB (unloaded automatically after 3 minutes unused) |
>
> The first-time setup (including `setup.bat`) auto-detects CUDA and installs the matching PyTorch (cu128 / cu126; older GPUs such as the GTX 10 series get cu126).

---

## Getting it

There are two ways, depending on how you want to use it. **If you just want to use it normally, the "portable version" is by far the easiest.**

### A. Portable version (recommended · no Python or CUDA needed)

[**Download the latest release**](https://github.com/cutetora/NoaTTS/releases/latest) → grab it from **Assets** and use it.

| Format | Steps | Best for |
|---|---|---|
| **Installer** `NoaTTS-Setup.exe` | Double-click to install → launch from `NoaTTS` on your desktop | The most common choice |
| **ZIP** `NoaTTS-portable-THIN.zip` | Extract → double-click `NoaTTS.exe` | People who prefer to extract and run |

- **Only on the first launch**, it **automatically downloads** the PyTorch matching your GPU (CUDA auto-detected) and the TTS models (about 8.5GB in total, a few minutes or more, internet required). It launches instantly from the second time on.
- **All you need is an NVIDIA GPU and the latest driver.** You don't have to install Python or the CUDA Toolkit yourself.
- Once initial setup finishes, **Voice Studio (the voice creation UI) opens automatically** as a stand-in tutorial.

### B. From source (for developers · provide git + Python yourself)

- **ZIP**: Get the latest main from the green "Code" → "Download ZIP".
- **git clone**:
  ```bash
  git clone https://github.com/cutetora/NoaTTS.git
  ```

> For this route, follow the "Setup" section below and install Python 3.12 / PyTorch yourself. `setup.bat` (in a winget environment) can also auto-install git / Python.

---

## Setup (when using from source)

> 💡 **If you want one-click usage, use "A. Portable version" above** (`NoaTTS-Setup.exe` / ZIP). No Python or CUDA needed.
>
> The following is the **developer procedure for running from source**. It **assumes you install Python 3.12 and CUDA-enabled PyTorch yourself** (because PyTorch depends on your environment's CUDA version, the portable version installs it automatically on first launch).

### Easy: `setup.bat` (for winget environments)

**Double-click `setup.bat`** and it automatically does the following:

1. Installs `git` / `Python 3.12` via winget (if missing)
2. Creates a `venv` (virtual environment)
3. Installs the CUDA build of PyTorch (2.10.x) matching your GPU
4. Installs the dependencies from `requirements.txt`, pinned to the installed PyTorch version
5. **Pre-downloads the TTS models** (several GB, a few minutes — downloaded here so the first launch is fast)

> ⚠️ `setup.bat` **automatically checks for an NVIDIA GPU and auto-detects the GPU's CUDA version** to install the matching PyTorch (auto-selects cu128 / cu126). If winget is available, it also auto-installs git / Python. In environments without winget, install git / Python manually before running it.

When it's done, launch with `run_tray.bat` (or `NoaTTS.exe`). If a `venv` (or `.venv`) exists, each bat / exe uses it automatically. The models are already fetched during setup, so you can use it immediately after launch.

### Manual setup

Python 3.12 is required (a requirement of Irodori-TTS v5). **Install PyTorch first**, then install the dependencies.
If you have [uv](https://docs.astral.sh/uv/), `pwsh scripts/setup_dev_env.ps1` does the steps below in one go and creates `.venv`.

1. Install **Python 3.12** (so it can be invoked with `py -3.12`).
2. Install **CUDA-enabled PyTorch 2.10.x** and torchcodec.
   ```bash
   pip install "torch>=2.10,<2.11" "torchaudio>=2.10,<2.11" --index-url https://download.pytorch.org/whl/cu128
   pip install "torchcodec>=0.10,<0.11"
   ```
3. Install the remaining dependencies (**git is required** because the TTS engine is fetched from GitHub).
   irodori-tts only specifies `torch>=2.10`, so **pin it to the torch version you installed** (without pinning, torch is overwritten by the CPU build). `python install_deps.py cu128` does steps 2 and 3 together.

```bash
pip freeze | findstr /b "torch" > torch-constraints.txt
pip install -r requirements.txt -c torch-constraints.txt
```

4. (Optional) Pre-downloading the models makes the first launch faster. If you skip this, they're fetched automatically on first launch.

```bash
python download_models.py
```

---

## How to launch

There are four ways, depending on your goal. For everyday use, **double-clicking `NoaTTS.exe`** is the easiest.

| What you want to do | How to launch | Description |
|---|---|---|
| Everyday use (recommended) | **Double-click `NoaTTS.exe`** | A launcher with an icon that starts the tray-resident app without showing a black console window (internally the same tray launch as `run_tray.bat`) |
| Tray-resident (bat version) | `run_tray.bat` | Tray icon + Web UI + daemon management, all together |
| Just read-aloud | `python noa_tts_daemon.py` | The daemon alone. Starts the HTTP API (:7870), file watching, and pipe |
| Voice creation Web UI alone | `run.bat` | The Gradio Voice Studio (:7860). Generation is delegated to the read-aloud daemon, so start the daemon too |

After it's tray-resident:

- **Click the tray icon** → opens Voice Studio (the Web UI)
- **Right-click the tray icon** → a menu for read-aloud settings, voice selection, model offloading, and more
- **If read-aloud fails to start** → the tray shows a notification, and the cause is written to `logs\daemon.log` (v2.0.1+)

Specify the daemon's voice with `--voice <name>` (default is `noa`). The bundled voices are `noa`, `man`, `man_soft`, `preset_cool` and `preset_soft`; you create other voices yourself from the Web UI.

```bash
python noa_tts_daemon.py --voice noa
```

> `NoaTTS.exe` is `noa_launcher.py` built with PyInstaller. To rebuild it yourself:
> ```bash
> py -3.12 -m PyInstaller --onefile --noconsole --icon assets/noa.ico --name NoaTTS noa_launcher.py
> ```

---

## HTTP API

> 🧩 **For developers:** **OpenAI TTS API compatible** (`/v1/audio/speech`). You can use it by **just swapping the base URL** of an existing OpenAI-TTS client. **Fully local · no API key required · no metered billing · your audio is never sent anywhere.**

While the daemon is running, opening `http://127.0.0.1:7870/` in a browser brings up a control panel.

| Method | Path | Description |
|---|---|---|
| `POST` | `/say` | Reads aloud the body (plain or JSON). Always reads even when the toggle is OFF |
| `POST` | `/say_wav` | Returns the synthesized WAV (does not play it). For when you want to play it on the client side |
| `POST` | `/say_dialogue` | Reads a multi-character dialogue, switching voices (`{"segments":[{"voice","text","speed?","caption?"},…]}`) |
| `POST` | `/v1/audio/speech` | **OpenAI TTS API compatible.** Usable as a drop-in replacement from an existing OpenAI-TTS client |
| `POST` | `/stop` | Interrupts the read-aloud |
| `POST` | `/voice` | Switches voice (`{"name": "..."}`) |
| `POST` | `/speed` | Changes speech speed (`{"speed": 1.0}`) |
| `POST` | `/gap` | Silence between sentences (seconds). Persisted to `gap.txt` |
| `POST` | `/nosplit` | Don't split sentences at or below this character count (default 60; 0 always splits at sentence ends). Persisted to `nosplit.txt` |
| `POST` | `/firstcut` | Target character count for early cutoff of the first sentence (default 0 = disabled). Persisted to `firstcut.txt` |
| `POST` | `/pause` | Cap on in-audio pauses (seconds, 0 for no processing). Persisted to `pause.txt` |
| `GET`·`POST` | `/model` | Query / switch the model in use |
| `GET`·`POST` | `/cache` | Query the audio cache / turn it on/off / clear it (`{"action":"clear"}`) |
| `POST` | `/toggle` | Toggle automatic read-aloud (`tts_auto.flag`) |
| `GET`  | `/vram` | VRAM usage status (total / NoaTTS / free) |
| `POST` | `/unload` | Unload models from VRAM. With no body, only the voice-design model; with `{"all":true}`, the read-aloud model too (it is loaded again on the next request). Returns 409 while reading or generating |
| `POST` | `/quit` | Shuts down the daemon |
| `GET`  | `/health` | Operating status (JSON with voice, speech speed, each adjustment value, model, the models in VRAM as `loaded`, etc.) |
| `GET`  | `/voices` | List of loadable voices (names usable for `voice`) |

> 🔧 **Output format**: The WAV returned by `/say_wav` is **24 kHz / mono / 16-bit PCM**. For `/v1/audio/speech`, you can choose `response_format` from `wav` / `mp3` / `flac` / `ogg` / `opus` / `aac` / `pcm` (all 24 kHz · mono-based).
> The text field in a request is **`text` for the native API** and **`input` for the OpenAI-compatible one** (the `Authorization` header is not required, and is ignored if sent).

#### Read-aloud options (shared by all endpoints)

`voice` / `speed` / `caption` / `cache` use the **same key names and meaning** on the four read-aloud endpoints. A value you specify applies to **that one request only** — the active voice and saved settings do not change.

| Option | Meaning | `/say` | `/say_wav` | `/say_dialogue` | `/v1/audio/speech` |
|---|---|:-:|:-:|:-:|:-:|
| `voice` | Read with another voice card just for this request (a name from `GET /voices`; case-insensitive) | ✓ | ✓ | ✓ per segment + a default for all | ✓ |
| `speed` | Speech-speed multiplier (clamped to 0.25–4.0; `0` = not specified → the voice card's speed) | ✓ | ✓ | ✓ per segment + a default for all | ✓ |
| `caption` | Emotion / speaking-style override (passed to v5 as a Style caption). Omitted = the voice's default; `""` = no emotion | ✓ | ✓ | ✓ per segment + a default for all | ✓ |
| `cache` | Use the audio cache (`true`/`false`). Omitted = follow the daemon's default | ✓ | ✓ | ✓ whole request only | ✓ |
| `volume` | Playback volume (0.0–1.0). **Persists for later read-alouds** | ✓ | − (no playback) | ✓ whole request only | − (no playback) |

- Only the body key differs: `text` for `/say` and `/say_wav`, `segments[].text` for `/say_dialogue`, `input` for `/v1/audio/speech`.
- **Invalid values return 400** (unknown `voice`, non-numeric `speed`, a `cache` that is not `true`/`false`, etc.). The error shape is `{"ok":false,"error":"…"}` for the `/say` family and the OpenAI shape `{"error":{"message":"…"}}` for `/v1`.
- Only `/v1/audio/speech` does **not** error on an unknown `voice` (e.g. OpenAI names such as `alloy`); it reads with the active voice so existing OpenAI clients keep working.
- `GET /voices` and `voice` use the same rule (a folder with `config.json` or `config.default.json`), so every listed name can be specified.

> ⚠️ **Changes from earlier versions**
> - `caption: ""` in `/say_dialogue` now means "no emotion" instead of "the voice's default emotion" (unified with `/say`). To follow the default, omit `caption` or use `null`.
> - `caption: null` in `/say` now means "the voice's default emotion" (it used to mean "no emotion"; use `""` for that).
> - `cache: null` now means "not specified (follow the daemon's default)" instead of OFF. `/say_wav` and `/v1/audio/speech` also follow the daemon's default (`tts_cache.flag`) when `cache` is omitted, so with the cache enabled their results are also kept in `cache/`.
> - `speed` is clamped to 0.25–4.0, and a non-numeric value returns 400 instead of 500.
> - An invalid `volume` in `/say` now returns 400 instead of being ignored.
> - Top-level `voice` / `speed` / `caption` in `/say_dialogue`, previously ignored, now act as defaults for all segments. `cache` / `volume` cannot be set per segment (they are ignored without an error).

> 💾 **Audio cache**: The same combination of "text + voice + speech speed + emotion" reuses an already-synthesized WAV and returns instantly. Enable it with `tts_cache.flag` or `POST /cache {"enabled":true}`.

### OpenAI TTS API compatible (`/v1/audio/speech`)

From an existing OpenAI Text-to-Speech client, you can swap in NoaTTS just by pointing the base URL at `http://127.0.0.1:7870/v1`. For `voice`, use a NoaTTS voice card name; `response_format` supports **`wav` / `mp3` / `flac` / `ogg` / `opus` / `aac` / `pcm`** (formats with no encoder in your environment fall back to `wav`).

```bash
curl http://127.0.0.1:7870/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"input":"こんにちは、ノアです","voice":"noa","response_format":"wav"}' --output out.wav
```

Examples:

```bash
# Plain text
curl -X POST http://127.0.0.1:7870/say -d "テストです。聞こえていますか？"

# JSON (with volume and emotion)
curl -X POST http://127.0.0.1:7870/say -H "Content-Type: application/json" \
  -d "{\"text\": \"おかえりなさい\", \"volume\": 0.8}"
```

Emojis, markdown symbols, and code blocks are stripped automatically on send (emotion emojis are kept).

### Automatic read-aloud (file watching)

While the `tts_auto.flag` file exists, changes to the contents of `_tts_say.txt` are read aloud automatically. Use this when you want an external script to read aloud by "just writing text to a file." Without the flag it's ignored (HTTP / pipe always read aloud regardless of the flag).

---

<a id="emotion-emoji"></a>

## Delivery

You can change **only the delivery while the voice (reference audio) stays the same**. The 話し方 (delivery) buttons are in "保存した声を調整" (adjust a saved voice) in Voice Studio and in the tray's "読み上げ設定" (read-aloud settings). Press one to insert a Japanese sentence describing the voice; press it again to remove it.

- When you write your own, describe pitch, speed and breath rather than just naming an emotion. 「怒りを押し殺した低い声で、ゆっくり凄むように話している。」 works far better than 「怒って」.
- Laughter and surprise do not come through very clearly in v5.

### Emotion emojis (for the API and integrations)

When text sent to `/say` and similar endpoints contains the emojis below, NoaTTS replaces them with an instruction of the same meaning. Ordinary decorative emojis are stripped.

| Emoji | Effect | Emoji | Effect |
|---|---|---|---|
| 😭 | Crying | 🤭 | Stifled chuckle |
| 😱 | Scream | 😮‍💨 | Sigh / breath |
| 😠 | Anger | 👂 | Whisper |
| 😰 | Agitation | 🌬️ | Out of breath |
| 🥺 | Trembling voice | ⏩ / 🐢 | Fast / slow |

> v5 does not use emojis for control. NoaTTS removes the emojis and passes them as a Japanese instruction (Style caption) with the same meaning as the table above (repeating the same emoji counts only once). In listening comparisons, laughter and anger did not come through clearly.

---

<a id="script"></a>
<a id="batch"></a>

## Script page

Open it from the "台本" (script) tab of Voice Studio. Load a script, choose a voice for each role, and generate all the audio files (for videos, games, etc.). ← Voice Studio へ戻る at the top left takes you back to the voice screens.

1. **Add a script** — paste lines such as `ノア「やっほー」` or `ノア：やっほー` with 貼り付けて作る, or open a CSV / Excel file with ファイルを開く. 見本 loads a ready-made sample
2. **Choose voices** — pick a voice for each role under 配役 on the left. Role and voice pairs are remembered, so the same role name gets the same voice in your next script
3. **Set the delivery** — select a line and press the buttons on the right. You can also change the delivery partway through a line
4. **Generate** — the button at the bottom right makes all the remaining lines. For a line you don't like, use 録り直す (retake) or 3 本作って選ぶ (make 3 and choose). Earlier takes are kept, so you can go back at any time
5. **Export** — 書き出す writes one WAV per line and `台本.csv` to `output/<script name>/`. You can open that CSV again later. A small window then shows where the files went, and フォルダを開く opens that folder. To open it later, use the folder button to the right of 書き出す

The script is saved automatically, but only one script is kept. Export it before opening another.

Sample scripts (with filled-in examples): [sample_script.xlsx](sample_script.xlsx) (Excel · recommended) / [sample_script.csv](sample_script.csv) (CSV). Both can also be opened in Google Sheets.

Script columns (any order · auto-recognized by header name):

| Column | Required | Description |
|---|---|---|
| `セリフ` (line) | ○ | The text to read aloud |
| `キャラ(性格)` (character) | | The role name. Lines with the **same string** belong to the same role and use the same voice. If blank, the role above is used |
| `ファイル名` (filename) | | Name of the exported WAV. If blank, it is made from the line number and text. Symbols other than `_` and `-` are removed |
| `セリフ仮名` (line kana) | | Only when a reading is wrong: write the whole line in kana |
| `感情` (emotion) | | Emotion (optional). A single character (喜 / 怒 / 哀 / 楽) is accepted but barely changes the voice. A sentence that also says how the voice sounds works much better, e.g. `泣きながら、声を震わせて話している` ("crying, with a trembling voice") |
| `Qwen3TTSシステムプロンプト` (Qwen3 TTS system prompt) | | Instructions for the manner of speaking and tone (optional), e.g. `耳元で囁くように、ひそひそ声で話している` ("whispering close to the ear"). Joined with the voice card's default emotion and the `感情` column, and passed to v5 as the Style caption. Works for both cloned and designed voices (the column name is kept from v1 for existing scripts) |
| `おすすめ` (recommended) | | Put `★` to mark the line as a candidate. The 採用候補 tab shows only those lines |
| `ID` | | Not used. A row whose leftmost cell starts with `■` is skipped as a separator heading |

### Listening check (聞き取りチェック)

Turn on 聞き取りチェック at the bottom right before generating, and each result is **transcribed with Whisper and compared with the line**. If they differ a lot, the line is **made again with a different seed, up to 3 takes**, and lines that still differ are flagged under 直す (fix). The transcription appears under each line. Turn it on later to check audio you already have.

- It finds **large differences**: different words, audio cut off partway, repeated phrases, or no voice
- ⚠️ **It misses almost all misread kanji**, because Whisper writes down the kanji that makes sense. It can also flag correct audio. Make the final check with your ears
- The first use downloads about 1.6 GB. It uses about 2.2 GB more VRAM while running. After 3 minutes without use, all but about 0.5 GB is freed (the rest when you close Voice Studio)

---

## Settings tab

What you can change in the 設定 (settings) tab of Voice Studio.

| Section | What it does |
|---|---|
| グラボのメモリ（VRAM）を空ける (free GPU memory) | Shows which models are loaded and unloads them on the spot. ボイス作成・台本の分を外す unloads the voice-design model and the Whisper model used by the listening check; 読み上げ用も外す（全部） also unloads the read-aloud model. You can also set how many seconds an unused model stays loaded |
| 読み上げの調整 (read-aloud tuning) | **読み方 (reading mode)**: 読み間違いを減らす (fewer misreadings) or メモリを節約 (save memory); also the gap between sentences, the padding at the end, the cap on pauses inside a sentence, the length up to which text is read in one go, the early cut of a long opening, and reuse of audio for identical text. These apply only when an AI or another app asks NoaTTS to read (the same values as `/gap` etc. in the HTTP API) |
| フォルダを開く (open folders) | Voice cards (`voices`), exported audio (`output`), script data (`script_data`) |
| マスコット (ノア) | Whether Noa is shown |
| モデル管理 (models) | List, download and switch the read-aloud model |

The voice in use, speech speed, auto read-aloud and voice clean-up are in ⚙️ 読み上げ設定 (read-aloud settings) in the tray.

> An unloaded model is loaded again automatically the next time something is read or generated (that one request waits about 10 seconds, depending on the PC). 💤 モデル退避 in the tray stops the whole read-aloud daemon, so use it when you want all the VRAM back; unloading from the 設定 tab leaves the CUDA base allocation (a few hundred MB).

## Voice cards

Place each voice's `config.json` (type, voice description, seed, reference audio, speech speed, etc.) and its reference audio under `voices/<name>/`. You can create and edit them from the Web UI (`run.bat`).

> ⚠️ **About the bundled voices**: The voices bundled in this repository are `noa`, `man`, `man_soft`, `preset_cool` and `preset_soft` (all self-made). If you redistribute this app with a voice you cloned (using a third party's recording as the reference audio), check the rights yourself.

### Deleting voices and the trash 🗑

Deleting a voice does **not** erase it immediately. It is moved to the `voices_trash/` folder (in the project root) and kept for **30 days**, after which it is deleted automatically. Within 30 days you can restore it.

- **Where**: open "⚙️ Settings" (読み上げ設定) from the tray and expand **"Voice cleanup" (ボイスの整理)**. Delete with 🗑 in the list (with a filter box); restore with "↩ Restore" on the "Trash" tab. The "Delete this voice" button in Voice Studio uses the same trash.
- **Voices that cannot be deleted**: the bundled voices (`noa`, `man`, `man_soft`, `preset_cool`, `preset_soft`) and **the voice currently in use for reading aloud**. They are shown greyed out with the reason.
- **Restoring**: if a voice with the same name already exists, it is restored as "`name_復元`" (restored).
- **When it is erased for good**: items older than 30 days are deleted automatically when the tray starts and whenever you delete a voice.
- ⚠️ `voices_trash/` lives inside the project folder. Re-installing the folder or running `git clean` also erases the trash.

---

## Folder structure (for developers)

The code is organized into packages by feature. The entry points and the settings-path baseline (`config.py`) remain directly at the root.

```
engine/   TTS synthesis core (irodori_v5_engine, remote_v5_engine, engine_control, audio_utils, models_catalog, emotion_emoji, text_utils, style_palette = delivery buttons, voice_check = audio cleanliness check, say_error = error messages, ai_prompt = text to paste into an AI)
voice/    Voice management (voice_manager, voice_creation, random_desc, voice_trash = trash bin)
ui/       Voice Studio UI parts (ui_voice_create/, settings_tab, look = appearance, mascot and noa_lines = Noa)
daemon/   Read-aloud daemon
script_page/ Script page (server, synth, listen = listening check, web/)
conf/     Settings & reading dictionary (settings.json※ / settings.default.json / reading_dict.json)
tests/    Tests
logs/     Run logs (daemon.log = output of the read-aloud daemon; not tracked by git)
assets/ docs/ voices/   Assets & data
```

The `.py` files directly at the root are the entry points (`app.py` / `tray.py` / `noa_tts_daemon.py` / `noa_launcher.py` / `tts_api_window.py` / `webview_window.py` / `download_models.py`), setup helpers (`install_deps.py` / `detect_cuda.py` / `verify_portable.py`), and the foundation referenced throughout (`config.py`). The `bat` files and `NoaTTS.exe` launch these by filename, so they haven't been moved.

> ※ `conf/settings.json` is generated by copying from `conf/settings.default.json` on first launch and is rewritten by user settings thereafter, so it's not under git management.

---

## Changelog

For changes, see [CHANGELOG.md](CHANGELOG.md). The latest version is **v2.0.3**. Recent changes are summarized in [What's new](#whats-new).

---

## License

This app's code is distributed under the [MIT License](LICENSE).
The licenses of the TTS models and bundled voices follow the terms of their respective providers.

- **Irodori-TTS** — both code and model are under the **MIT license** and **commercial use is allowed** ([code](https://github.com/Aratako/Irodori-TTS) / model cards: [Irodori-TTS-v5-Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small) · [Irodori-TTS-v5-Small-MF](https://huggingface.co/Aratako/Irodori-TTS-v5-Small-MF)).
  However, **cloning the voice of a real person (voice actors, celebrities, etc.) without their consent, and creating deepfakes or misinformation, is prohibited**.

> ⚠️ The final permissibility of use (including commercial use) **depends on the licenses of the model you use, the source audio you cloned from, and each dependent component — please confirm and decide for yourself**. This project bears no responsibility for the results of such use.
