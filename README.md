[![Release](https://img.shields.io/github/v/release/cutetora/NoaTTS?color=ff69b4)](https://github.com/cutetora/NoaTTS/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/cutetora/NoaTTS/total?color=success)](https://github.com/cutetora/NoaTTS/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows-0078D6)](#)
[![Engine](https://img.shields.io/badge/engine-Irodori--TTS%20v5-8A2BE2)](#)


<div align="left">
  <img src="https://count.getloli.com/get/@cutetora-noatts?theme=moebooru" alt="visitors" height="32">
</div>

**日本語** | [English](README.en.md) | [中文](README.zh.md)

# NoaTTS

### Irodori-TTS を、Python もコマンドも無しで使える Windows アプリ。
> 🙏 音声合成モデルは [**Irodori-TTS**](https://github.com/Aratako/Irodori-TTS)（Aratako 氏）の v5 を使用しています。
> **NoaTTS はそれを"使いやすくする"ためのアプリです。**
> 
**好きな声でキャラを喋らせる、日本語の素晴らしいTTSをローカルで簡単に。** テキストを入力すると、作った声で読み上げます。
動作は**あなたのPCの中だけで完結**します（生成した音声は外部に送られません）。
声の作成など難しい設定は、マスコット「ノア」が画面で案内してくれます。

<p align="center"><img src="assets/mascot.png" alt="マスコット ノア" height="150"></p>

>  **使えるか30秒チェック**：お使いのPCに **NVIDIA（GeForce / RTX）のグラフィックボード**（VRAM 6GB 以上）は付いていますか？
> 付いていれば、たいてい動きます。付いていない（ノートPCの内蔵グラフィックのみ等）と、残念ながら動きません。
> OSは **Windows** 推奨です。**初回の準備のときだけネット接続が必要**（以降はオフラインで動きます）。

<a id="whats-new"></a>

## 🆕 最近の更新

| 版 | 主な内容 |
|---|---|
| **v2.0.1** | 読み上げが起動の途中で止まったら、トレイから通知が出るように。開発用フォルダの `NoaTTS.exe` が古い Python で起動していた問題を修正 |
| **v2.0.0** | **Irodori-TTS v5 だけで動くように**。読み上げが速くなり（1 文 約 1 秒）、ボイスデザインも v5 で作れます。Qwen3-TTS・Irodori v3・軽量モードは外しました（[解説](#irodori-v5)・[v1 からの更新の注意](#upgrade-v2)） |
| **v1.4.2** | README を整理（この「最近の更新」と、デザイン → クローンカードの解説を追加） |
| **v1.4.1** | **インストーラーでアップデート**できるように。アプリを起動したまま更新でき、作ったボイス・設定・読み辞書への追記は残ります |
| **v1.4.0** | **デザインの声を、そのままクローンカードに保存**（[解説](#design-to-clone)）／**ボイスの整理（ゴミ箱）**／読み上げ API のオプション共通化 |

くわしくは [CHANGELOG.md](CHANGELOG.md) と [Releases](https://github.com/cutetora/NoaTTS/releases) を見てください。

> **更新のしかた**
> - **インストーラー版**: 新しい `NoaTTS-Setup.exe` をそのまま実行します（アプリは起動したままで構いません）。ボイスと設定は残ります。
> - **ポータブル ZIP 版**: アプリを終了して、今のフォルダに**上書き展開**します。ボイスと設定は残ります。読み辞書（`conf/reading_dict.json`）に追記している場合は、先に退避してください（上書きされます）。
>   **v1 から v2 へは上書き展開しないでください**（下の注意を参照）。

<a id="upgrade-v2"></a>

> **⚠️ v1 から v2.0.0 への更新**
> - 同梱の Python が 3.11 から 3.12 に変わりました。**初回起動でライブラリ（約 4GB）とモデル（約 4.5GB）を入れ直します。**
> - **インストーラー版**はそのまま `NoaTTS-Setup.exe` を実行すれば、古い Python を自動で消してから入れ直します。
> - **ZIP 版**は**新しいフォルダに展開**し、古いフォルダから `voices\` と `conf\settings.json`（と追記した `conf\reading_dict.json`）をコピーしてください。上書き展開すると古いライブラリが混ざって起動できません。
> - **ボイスデザインで作った声は、カードのサンプル音声（`sample.wav`）を参照にして読みます。** サンプル音声の無いデザインの声は、Voice Studio で作り直してください（クローンの声はそのまま使えます）。
> - Qwen3-TTS の「カスタムボイス」で作った声は、話者の指定が効かず、読むたびに違う声になります。必要ならクローンで作り直してください。
> - v1 で落としたモデル（Irodori v3・Qwen3）は、もう使いません。容量が気になる場合は、Hugging Face のキャッシュ（既定は `%USERPROFILE%\.cache\huggingface\hub`）から `models--Aratako--Irodori-TTS-500M-v3`・`models--Aratako--Irodori-TTS-600M-v3-VoiceDesign`・`models--Qwen--*`・`models--kizuna-intelligence--*` を消してください。

## 🔊 まずは聴いてみて（音声サンプル）

** 女性ボイス「ノア」** — 明るく元気なサポート役（▶ で再生）

https://github.com/user-attachments/assets/a0c556e4-ef7d-4d99-a997-6905e4ffd74f

<!-- DROP-NOA-MP4-HERE -->

###  [**ほかの声・感情・クローンも、再生ページで聴く →**](https://cutetora.github.io/NoaTTS/audio.html)

-  **男性ボイス「man」** — 快活で皮肉屋な冒険家風
-  **感情表現**（すべて同じ声質 含み笑い・怒り・泣き・震え声）
-  **ボイスクローン** — 数秒の音声から声を再現（元の声 → 複製した声）

>  クローンの参照音声に「つくよみちゃんのサンプルボイス」を使用（ソフト紹介目的の掲載）。
> 　使用素材：つくよみちゃんのサンプルボイス <https://tyc.rei-yumesaki.net/material/voice/sample-voice/>

## できること

### 好きな声を作れる（2つの方法）
| 方法 | こんな人に | かんたんさ |
|---|---|---|
| **ボイスクローン** | 手持ちの **3〜10秒の音声**から、その声を再現したい | ★★★ |
| **ボイスデザイン** | 欲しい声質を「声の説明」の文章から作りたい | ★★（現在おすすめ） |

> 作った声は「ボイスカード」として保存・切替できます。
> （商用利用・クローンの注意点は[ライセンス](#ライセンス)を参照）
>
> 🛠 作成を助ける機能：参照音声に BGM が入っていても **BGM除去（Demucs）** でボーカルを抽出／
> 保存前に **5シード比較**で良い声を選び、**喜怒哀楽で試聴**して感情の乗りを確認できます。

![Voice Studio](assets/screenshots/voice-studio.png)

> 保存前に seed・話速を調整して試聴できます。
> ![ボイス調整](assets/screenshots/voice-tuning.png)

<a id="design-to-clone"></a>

### デザインの声を、そのままクローンカードに（v1.4.0〜）

ボイスデザインは「声の説明」から好みの声を作れますが、**生成のたびに声が少し揺れます**。
気に入ったサンプルを**ワンクリックでクローンカードに変えて固定**すれば、どんなセリフでもブレない“自分だけのボイスカード”になります。

```mermaid
flowchart LR
  A["① 声の説明を書く<br/>(ボイスデザイン)"] --> B["② サンプルを5つ生成<br/>(seed 違い)"]
  B --> C["③ 一番近い1つを選ぶ"]
  C --> D["④ クローンカードとして保存"]
  D --> E["完成: 声が固定されたカード"]
```

**やり方**（Voice Studio →「A. ボイスデザイン」タブ）

1. 「声の説明」を書き、**テスト文は読み上げて4〜10秒ぶんの長さ**にします（この音声が、のちのクローンの参照音声になります）。
2. **生成数を 5** にして「サンプル生成」。`seed=…` の違うサンプルを聴き比べて、イメージに一番近い1つを選びます。ザラザラした声は自動で作り直し（1 サンプル 3 回まで）、直らなければ「⚠ ザラザラかも」と出ます。全部に出る時は「声の説明」の言葉を変えてください（自動の判定なので、見逃しもあります）。
3. 「保存サンプル番号」でそのサンプルを選び、「クローンカード名」を決めます（空なら「キャラ名_clone」）。
4. **「クローンカードとして保存」**を押します。

**自動で引き継がれるもの**

| デザインで作ったもの | クローンカードでは |
|---|---|
| 選んだサンプルの音声 | 参照音声（前後の無音は自動でカット） |
| サンプルを作ったときのテスト文 | 参照音声の書き起こし |
| そのサンプルの seed | カードの seed |

v5 は参照音声をそのまま使うので、保存してすぐ読み上げに使えます。

**ポイント**
- 参照音声は **3〜10秒**が目安です。外れると警告が出ます（保存はできます。テスト文の長さを変えて生成し直すと安定します）。
- 同名のカードがあるときは、既定では**上書きしません**。「同名カードがあれば上書きを許可」にチェックを入れると置き換えます。保存に失敗したときは元のカードに戻り、チェックは保存のたびに外れます。
- 声質を決めるのは**参照音声**です。クローンの seed は抑揚の揺れを固定するだけなので、seed を引き継いでも声質は seed では決まりません。

手動でやる場合は、サンプルをダウンロードして「B. ボイスクローン」タブの「参照音声」に入れ、「クローン生成」→「保存」でも同じです。

> 💡 「声の説明」が浮かばないときは、ChatGPT や Claude などのAIに「〇〇なキャラの声の特徴を挙げて」と頼むと下書きが一瞬で作れます（任意）。

### 🥺 感情を込められる
「泣く」「囁く」「静かな怒り」などの**話し方ボタンを押すだけ**で、**声はそのままに言い方を変えられます**（[話し方の指定](#emotion-emoji)）。
ボタンは声の様子を書いた文を入れるので、自分の言葉で書き足すこともできます。

### 📄 台本をまとめて音声化（セリフ一括生成）
**CSV/Excelの台本**を読み込み、キャラごとに声を割り当てて**一気に生成**。
動画・ゲーム・ボイスドラマ・朗読の素材作りに。一本ずつ書き出す手間がいりません。

![セリフ一括生成](assets/screenshots/batch-generate.png)

> 生成後は1行ずつ音声長・声質チェック・書き起こしを確認、NG行だけ再生成できます。
> ![生成結果とチェック](assets/screenshots/batch-result.png)

### 🔔 作った声を“常駐の読み上げ係”に
システムトレイに常駐し、テキストを送るだけで読み上げ。作業完了の通知などに便利。
他のアプリやスクリプトからも呼び出せます（**[OpenAI TTS API 互換](#http-api)**・ローカル完結／APIキー不要・くわしい人向け）。

![読み上げ設定ウィンドウ](assets/screenshots/tts-settings.png)

> テスト読み上げ・話し方ボタン・API の使い方もこの画面から。
> ![テスト読み上げとAPI](assets/screenshots/tts-api.png)

<a id="irodori-v5"></a>

### ⚡ Irodori-TTS v5（v2.0.0〜）
読み上げも Voice Studio も [Irodori-TTS](https://github.com/Aratako/Irodori-TTS) v5 で生成します。

- **速い** — 読み上げには公式の高速版 [Irodori-TTS-v5-Small-MF](https://huggingface.co/Aratako/Irodori-TTS-v5-Small-MF) を使います。1 文の生成は 0.7〜1.1 秒でした（RTX 5090 での実測）。
- **モデルは 1 つを共有** — Voice Studio の生成（クローン・試聴・チューニング・台本の一括生成）は、読み上げ係（daemon）が引き受けます。同じモデルを使うので VRAM が増えません。そのぶん、**Voice Studio を使う時も読み上げ係が起動している必要**があります（トレイから起動すれば両方立ちます）。
- **ボイスデザイン** — 声の説明文から作る時だけ、元モデル [Irodori-TTS-v5-Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small) を読み込みます（高速版は声の説明文を読めないため）。初回はダウンロード（約 4.5GB）と読み込みで 1 分ほどかかり、使っている間は VRAM を約 4.5GB 余分に使います。最後に使ってから 3 分たつと自動で外します。
- **デザインの声の読み上げ** — 高速版は、カードのサンプル音声（`sample.wav`）を参照にして読みます。サンプル音声の無いデザインの声は読めません。
- **話し方の指定** — 声の様子を書いた日本語の文（Style caption）で言い方が変わります。v5 は絵文字を制御に使わないため、文中の感情絵文字は NoaTTS が外して、近い意味の文に置き換えます（[話し方の指定](#emotion-emoji)）。
- 日本語専用です。v5 の音声には、本家の既定どおり透かし（SilentCipher）が入ります。

---

## 技術的な特徴

- **TTSエンジン** — [Irodori-TTS](https://github.com/Aratako/Irodori-TTS) v5（読み上げは高速版 MF、ボイスデザインは元モデル）
- **VRAM常駐デーモン** — 初回ロード後は待ち時間なしで読み上げ（約3.6GB）。Voice Studio も同じモデルを使う
- **モデル退避** — トレイの「💤 モデル退避」で VRAM を空けられる。画像生成やゲームなど重いアプリと交互に使いやすい
- **3つの入力経路** — HTTP API / ファイル監視 / Windows named pipe

---

## 動作環境

> Windows 推奨（開発・検証環境）。named pipe 経路は Windows のみですが、**HTTP API / ファイル監視の経路は Mac / Linux でも動く設計**です（v1.1.0〜・Mac/Linux は未検証）。GPU は NVIDIA + CUDA が前提です（CPU のみでの動作は実用的ではありません）。

**最小スペック**（読み上げと、クローンでの声作り）
→ Windows 10/11 (64bit) ／ NVIDIA GPU **VRAM 6GB**（実使用 約3.6GB）／ RAM 8GB ／ SSD 空き 20GB

**推奨スペック**（ボイスデザインも使う）
→ Windows 11 ／ NVIDIA RTX 系 **VRAM 10GB〜**（読み上げ約3.6GB＋ボイスデザイン中は約4.5GB）／ RAM 16GB〜 ／ SSD 空き 30GB〜

| 項目 | 最小 | 推奨 |
|---|---|---|
| OS | Windows 10 / 11 (64bit) | Windows 11 (64bit) |
| GPU | NVIDIA（CUDA対応）／VRAM 6GB〜 | NVIDIA RTX 系／VRAM 10GB〜 |
| ドライバ | CUDA 12.6 以上に対応した NVIDIA ドライバ | 最新の NVIDIA ドライバ（RTX 50 系は CUDA 12.8 以上が必須） |
| メモリ (RAM) | 8GB | 16GB〜 |
| ストレージ | SSD 空き 20GB〜 | SSD 空き 30GB〜 |
| Python | 3.12 | 3.12 |
| PyTorch | torch 2.10 系の CUDA 版 | 動作確認: torch 2.10.0+cu128 / CUDA 12.8 |

> ⚠️ **VRAM 実測値**（CUDAコンテキスト込み）
>
> | 使い方 | VRAM |
> |---|---|
> | 読み上げ（Voice Studio のクローン・試聴・一括生成も含む） | **約3.6GB** |
> | ＋ ボイスデザイン中（元モデル） | ＋約4.5GB（3 分使わなければ自動で外す） |
>
> CUDA は初回セットアップ（`setup.bat` も）が自動検出して合う PyTorch を入れます（cu128 / cu126。GTX 10 系など古い GPU は cu126）。

---

## 入手

使い方に合わせて2通り。**普通に使いたいだけなら「ポータブル版」が圧倒的にラク**です。

### A. ポータブル版（おすすめ・Python も CUDA も不要）

[**最新リリースをダウンロード**](https://github.com/cutetora/NoaTTS/releases/latest) → **Assets** から落として使います。

| 形式 | 手順 | 向き |
|---|---|---|
| **インストーラ** `NoaTTS-Setup.exe` | ダブルクリックでインストール → デスクトップの `NoaTTS` から起動 | 一番普通 |
| **ZIP** `NoaTTS-portable-THIN.zip` | 展開 → `NoaTTS.exe` をダブルクリック | 展開して使いたい人 |

- **初回起動だけ**、GPU に合った PyTorch（CUDA 自動検出）と TTS モデルを**自動ダウンロード**します（合わせて約 8.5GB・数分〜、ネットが要ります）。2回目以降は即起動。
- **必要なのは NVIDIA GPU＋最新ドライバだけ。** Python や CUDA Toolkit を自分で入れる必要はありません。
- 初回セットアップが終わると、チュートリアル代わりに **Voice Studio（声作成UI）が自動で開きます**。

### B. ソースから（開発者向け・git + Python を自分で用意）

- **ZIP**: 緑の「Code」→「Download ZIP」で main の最新を取得。
- **git clone**:
  ```bash
  git clone https://github.com/cutetora/NoaTTS.git
  ```

> こちらは下の「セットアップ」に従って Python 3.12 / PyTorch を自分で導入します。`setup.bat`（winget 環境）が git / Python も自動導入できます。

---

## セットアップ（ソースから使う場合）

> 💡 **ワンクリックで使いたいなら上の「A. ポータブル版」**（`NoaTTS-Setup.exe` / ZIP）を使ってください。Python も CUDA も不要です。
>
> 以下は **ソースから動かす開発者向け**の手順です。**Python 3.12 と CUDA 対応 PyTorch を自分で入れる前提**になります（PyTorch は環境の CUDA バージョンに依存するため、ポータブル版では初回起動時に自動導入しています）。

### 簡単: `setup.bat`（winget 環境向け）

**`setup.bat` をダブルクリック** すると、以下を自動でやります:

1. `git` / `Python 3.12` を winget で導入（無い場合）
2. `venv`（仮想環境）を作成
3. GPU に合った CUDA 版 PyTorch（2.10 系）を導入
4. `requirements.txt` の依存を、PyTorch の版を固定して導入
5. **TTSモデルを事前ダウンロード**（数GB・数分。ここで落とすので初回起動が速い）

> ⚠️ `setup.bat` は **NVIDIA GPU を自動チェックし、GPU の CUDA バージョンも自動検出**して合う PyTorch を導入します（cu128 / cu126 を自動選択）。winget があれば git / Python も自動導入。winget が無い環境では、git / Python を手動で入れてから実行してください。

終わったら `run_tray.bat`（または `NoaTTS.exe`）で起動します。`venv`（または `.venv`）があれば各 bat / exe は自動でそれを使います。モデルは setup 時に取得済みなので、起動後すぐ使えます。

### 手動セットアップ

Python 3.12 が必要です（Irodori-TTS v5 の要件）。**先に PyTorch を入れてから** 依存をインストールします。
[uv](https://docs.astral.sh/uv/) があれば `pwsh scripts/setup_dev_env.ps1` で以下をまとめて行い、`.venv` を作ります。

1. **Python 3.12** を導入（`py -3.12` で呼べる状態にする）。
2. **CUDA 対応の PyTorch 2.10 系**と torchcodec を導入。
   ```bash
   pip install "torch>=2.10,<2.11" "torchaudio>=2.10,<2.11" --index-url https://download.pytorch.org/whl/cu128
   pip install "torchcodec>=0.10,<0.11"
   ```
3. 残りの依存をインストール（TTS エンジンを GitHub から取得するため **git が必要**）。
   irodori-tts は `torch>=2.10` としか指定していないため、**入れた torch の版に固定**して入れます（固定しないと CPU 版の torch で上書きされます）。`python install_deps.py cu128` で 2・3 をまとめて行えます。

```bash
pip freeze | findstr /b "torch" > torch-constraints.txt
pip install -r requirements.txt -c torch-constraints.txt
```

4. （任意）モデルを事前ダウンロードしておくと初回起動が速くなります。省略した場合は初回起動時に自動取得されます。

```bash
python download_models.py
```

---

## 起動方法

目的に応じて4通り。普段使いは **`NoaTTS.exe` をダブルクリック** が一番ラク。

| やりたいこと | 起動方法 | 説明 |
|---|---|---|
| 普段使い（おすすめ） | **`NoaTTS.exe` をダブルクリック** | アイコン付きで黒窓を出さずにトレイ常駐を起動するランチャー（中身は `run_tray.bat` と同じくトレイ起動） |
| トレイ常駐（bat 版） | `run_tray.bat` | トレイアイコン + Web UI + デーモン管理をまとめて |
| 読み上げだけ使う | `python noa_tts_daemon.py` | デーモン単体。HTTP API(:7870)・ファイル監視・pipe が立つ |
| ボイス作成 Web UI 単体 | `run.bat` | Gradio の Voice Studio(:7860)。生成は読み上げデーモンに頼むので、デーモンも起動しておく |

トレイ常駐後の操作:

- **トレイアイコンをクリック** → Voice Studio（Web UI）を開く
- **トレイアイコンを右クリック** → 読み上げ設定・ボイス選択・モデル退避などのメニュー
- **読み上げが起動できなかった時** → トレイから通知が出ます。原因は `logs\daemon.log` に残ります（v2.0.1〜）

デーモンのボイスは `--voice <名前>` で指定（既定は `noa`）。同梱ボイスは `noa`・`man`・`preset_cool`・`preset_soft` で、
ほかのボイスは Web UI から自分で作成します。

```bash
python noa_tts_daemon.py --voice noa
```

> `NoaTTS.exe` は `noa_launcher.py` を PyInstaller でビルドしたものです。自分で作り直す場合:
> ```bash
> py -3.12 -m PyInstaller --onefile --noconsole --icon assets/noa.ico --name NoaTTS noa_launcher.py
> ```

---

## HTTP API

> 🧩 **開発者向け：** **OpenAI TTS API 互換**（`/v1/audio/speech`）。既存の OpenAI-TTS クライアントの**ベースURLを差し替えるだけ**で使えます。**完全ローカル動作・APIキー不要・従量課金なし・音声は外部に送られません**。

デーモン起動中、`http://127.0.0.1:7870/` をブラウザで開くとコントロールパネルが出ます。

| メソッド | パス | 説明 |
|---|---|---|
| `POST` | `/say` | 本文（プレーン or JSON）を読み上げ。トグルOFFでも必ず読む |
| `POST` | `/say_wav` | 合成WAVを返す（再生しない）。クライアント側で再生したい時に |
| `POST` | `/say_dialogue` | 複数キャラの掛け合いを声を切り替えて連続再生（`{"segments":[{"voice","text","speed?","caption?"},…]}`） |
| `POST` | `/v1/audio/speech` | **OpenAI TTS API 互換**。既存の OpenAI-TTS クライアントから差し替えで使える |
| `POST` | `/stop` | 読み上げを中断 |
| `POST` | `/voice` | ボイス切替（`{"name": "..."}`） |
| `POST` | `/speed` | 話速変更（`{"speed": 1.0}`） |
| `POST` | `/gap` | 文間の無音（秒）。`gap.txt` に永続化 |
| `POST` | `/nosplit` | この文字数以下は文分割しない。`nosplit.txt` に永続化 |
| `POST` | `/firstcut` | 1文目の早切り目標文字数（0で無効）。`firstcut.txt` に永続化 |
| `POST` | `/pause` | 音声内ポーズ上限（秒、0で無加工）。`pause.txt` に永続化 |
| `POST` | `/tailpad` | 読み上げ末尾の余韻（秒）。語尾の欠け防止。`tailpad.txt` に永続化 |
| `GET`·`POST` | `/model` | 使用モデルの照会・切替 |
| `GET`·`POST` | `/cache` | 音声キャッシュの照会・ON/OFF・クリア（`{"action":"clear"}`） |
| `POST` | `/toggle` | 自動読み上げ（`tts_auto.flag`）の切替 |
| `GET`  | `/vram` | VRAM 使用状況（全体／NoaTTS／空き） |
| `POST` | `/quit` | デーモンを終了 |
| `GET`  | `/health` | 稼働状態（ボイス・話速・各調整値・モデル等のJSON） |
| `GET`  | `/voices` | 読み込めるボイスの一覧（`voice` 指定に使える名前） |

> 🔧 **出力フォーマット**：`/say_wav` が返す WAV は **24 kHz / モノラル / 16-bit PCM** です。`/v1/audio/speech` は `response_format` で `wav` / `mp3` / `flac` / `ogg` / `opus` / `aac` / `pcm` を選べます（いずれも 24 kHz・モノラル系）。
> リクエストのテキスト項目は、**独自APIは `text`**、**OpenAI互換は `input`** です（`Authorization` ヘッダは不要・送っても無視されます）。

#### 読み上げオプション（全エンドポイント共通）

`voice` / `speed` / `caption` / `cache` は、4つの読み上げ系エンドポイントで**同じキー名・同じ意味**で指定できます。指定した値は**その1回だけ**有効で、アクティブ声や保存済みの設定は変わりません。

| オプション | 意味 | `/say` | `/say_wav` | `/say_dialogue` | `/v1/audio/speech` |
|---|---|:-:|:-:|:-:|:-:|
| `voice` | その読み上げだけ別ボイスカードの声で読む（`GET /voices` の名前。大文字小文字は区別しない） | ○ | ○ | ○ 各セグメント＋全体の既定 | ○ |
| `speed` | 話速の倍率（0.25〜4.0 に丸める。`0` は指定なし＝ボイスカードの話速） | ○ | ○ | ○ 各セグメント＋全体の既定 | ○ |
| `caption` | 感情・話し方の上書き（v5 の Style caption として渡す）。省略＝ボイスの既定、`""`＝感情なし | ○ | ○ | ○ 各セグメント＋全体の既定 | ○ |
| `cache` | 音声キャッシュの利用（`true`/`false`）。省略＝デーモンの既定に従う | ○ | ○ | ○ 全体のみ | ○ |
| `volume` | 再生音量（0.0〜1.0）。**以降の読み上げにも続きます** | ○ | − 再生しないため | ○ 全体のみ | − 再生しないため |

- 本文のキーだけは異なります: `/say`・`/say_wav` は `text`、`/say_dialogue` は `segments[].text`、`/v1/audio/speech` は `input`。
- **不正な値は 400**（存在しない `voice`、数値でない `speed`、`true`/`false` でない `cache` など）。エラーの形は `/say` 系が `{"ok":false,"error":"…"}`、`/v1` が OpenAI 形式 `{"error":{"message":"…"}}` です。
- `/v1/audio/speech` だけは、存在しない `voice`（`alloy` など OpenAI の名前）を**エラーにせずアクティブ声で読みます**（既存の OpenAI クライアントをそのまま使えるように）。
- `GET /voices` と `voice` 指定は同じ規則（`config.json` か `config.default.json` を持つフォルダ）なので、一覧に出る名前は必ず指定できます。

> ⚠️ **旧バージョンからの変わる点**
> - `/say_dialogue` の `caption: ""` は「ボイスの既定の感情」ではなく「感情なし」になりました（`/say` と同じ意味に統一）。既定に従いたい時は `caption` を書かないか `null` にします。
> - `cache: null` は「OFF」ではなく「指定なし（デーモンの既定に従う）」になりました。
> - `/say_wav`・`/v1/audio/speech` も、`cache` を省略した時はデーモンの既定（`tts_cache.flag`）に従います。キャッシュを有効にしている場合は、これらのリクエストの合成結果も `cache/` に残ります。
> - `speed` は 0.25〜4.0 に丸めるようになり、数値でない値は 500 ではなく 400 になります。
> - `/say` の `caption: null` は「感情なし」ではなく「ボイスの既定の感情」になりました（感情なしは `""`）。
> - `/say` の不正な `volume` は、無視して読み上げる代わりに 400 になります。
> - `/say_dialogue` のトップレベルの `voice` / `speed` / `caption` は、以前は無視されていましたが、全セグメントの既定として効くようになりました。
> - セグメント単位の `cache` / `volume` は指定できません（書いてもエラーにならず無視されます）。

> 💾 **音声キャッシュ**：同じ「テキスト＋ボイス＋話速＋感情」の組み合わせは、合成済み WAV を再利用して即座に返します。`tts_cache.flag` または `POST /cache {"enabled":true}` で有効化。

### OpenAI TTS API 互換（`/v1/audio/speech`）

既存の OpenAI Text-to-Speech クライアントから、ベースURLを `http://127.0.0.1:7870/v1` に向けるだけで NoaTTS に差し替えできます。`voice` には NoaTTS のボイスカード名、`response_format` は **`wav` / `mp3` / `flac` / `ogg` / `opus` / `aac` / `pcm`** に対応（環境にエンコーダが無い形式は `wav` にフォールバック）。

```bash
curl http://127.0.0.1:7870/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"input":"こんにちは、ノアです","voice":"noa","response_format":"wav"}' --output out.wav
```

例:

```bash
# プレーンテキスト
curl -X POST http://127.0.0.1:7870/say -d "テストです。聞こえていますか？"

# JSON（音量・感情つき）
curl -X POST http://127.0.0.1:7870/say -H "Content-Type: application/json" \
  -d "{\"text\": \"おかえりなさい\", \"volume\": 0.8}"
```

絵文字・マークダウン記号・コードブロックは送信時に自動除去されます（感情絵文字は残ります）。

### 自動読み上げ（ファイル監視）

`tts_auto.flag` ファイルが存在する間、`_tts_say.txt` の内容が書き換わると自動で読み上げます。
外部スクリプトから「テキストをファイルに書くだけ」で読み上げさせたい場合に使います。フラグが無ければ無視されます（HTTP / pipe はフラグに関係なく常に読み上げ）。

---

<a id="emotion-emoji"></a>

## 話し方の指定

**声（参照音声）はそのままに、言い方だけ**を変えられます。「話し方」のボタンは、Voice Studio の「保存済みボイス調整」とトレイの「読み上げ設定」にあります。押すと声の様子を書いた文が入り、もう一度押すと外れます。

- 自分で書く時は、感情の名前だけでなく、声の高さ・速さ・息づかいまで書くとよく効きます。「怒って」より「怒りを押し殺した低い声で、ゆっくり凄むように話している。」
- 笑い・驚きは、v5 ではあまりはっきり出ません。

### 感情絵文字（API・外部連携向け）

`/say` などに送るテキストに次の絵文字が入っていると、同じ意味の指示文に置き換えて渡します。通常の装飾絵文字は除去されます。

| 絵文字 | 効果 | 絵文字 | 効果 |
|---|---|---|---|
| 😭 | 泣き | 🤭 | 含み笑い |
| 😱 | 悲鳴 | 😮‍💨 | 溜息・吐息 |
| 😠 | 怒り | 👂 | 囁き |
| 😰 | 動揺 | 🌬️ | 息切れ |
| 🥺 | 震え声 | ⏩ / 🐢 | 早口 / ゆっくり |

> v5 は絵文字を制御に使いません。NoaTTS が絵文字を外し、上の表と同じ意味の日本語の指示文（Style caption）にして渡します（同じ絵文字を重ねても 1 回分です）。聞き比べでは、笑い・怒りははっきりとは出ませんでした。

---

## セリフ一括生成

台本（CSV / Excel）を読み込み、登場キャラごとにボイスを割り当てて、まとめて音声ファイルを生成できます（動画・ゲームのセリフ作りなどに）。キャラ⇔ボイスの割り当ては **プリセット**として `presets/<名前>.json` に保存・呼び出しできます。Web UI の「セリフ一括生成」タブから操作します。

サンプル台本（記入例つき）: [sample_script.xlsx](sample_script.xlsx)（Excel・推奨） / [sample_script.csv](sample_script.csv)（CSV）。どちらも Google スプレッドシートでも開けます。「テンプレート作成」ボタンを押すと、このサンプルがその場でセリフテーブルに読み込まれ、編集してそのまま「上書き保存」できます（ダウンロードも可）。

台本の列（順不同・見出し名で自動認識）:

| 列 | 必須 | 説明 |
|---|---|---|
| `ID` | ○ | 通し番号。`■` で始めると区切り見出し行になり生成対象から外れる |
| `キャラ(性格)` | ○ | 声の性格を文章で。**同じ文字列**のキャラには同じボイスが割り当たる |
| `ファイル名` | ○ | 出力WAV名。半角英数と `_ - .` 推奨（全角・記号は除去される） |
| `セリフ` | ○ | 読み上げる本文 |
| `セリフ仮名` | | 読みが不安な語だけ仮名で上書き（任意） |
| `感情` | | 感情（任意）。喜 / 怒 / 哀 / 楽 の 1 文字でも読めますが、声はあまり変わりません。「泣きながら、声を震わせて話している」のように、声の出し方まで文で書くほうがはっきり変わります |
| `Qwen3TTSシステムプロンプト` | | 話し方・口調の指示（任意。例: `耳元で囁くように、ひそひそ声で話している`）。ボイスカードの既定の感情・`感情` 列とつないで、v5 の Style caption として渡します。クローン・デザインのどちらの声にも効きます（列名は既存の台本のために v1 のまま残しています） |
| `おすすめ` | | `★` を入れると採用候補マーク。読み込み時に件数集計される |

### 生成後の自動チェック（おまけ機能）

生成した音声を **Whisper でセリフ照合**し、**声の性別（F0）** もチェックします。NG だった行は
**seed を変えて最大3回まで自動リトライ**。`★` 行のみ生成・1行が長すぎる場合の ⚠️ 警告・
行単位の再生成・NGレポート（`ng_report.txt`／NG行のExcel出力）にも対応します。

> ⚠️ **このチェックは完全ではありません。** Whisper の聞き取りや F0 判定には誤りもあり、
> 正しい音声を NG と誤判定したり、その逆もあります。**あくまで目安**として使い、
> 最終的な採否は耳で確認してください。

---

## ボイスカード

`voices/<名前>/` にボイスごとの `config.json`（種類・声の説明・seed・参照音声・話速など）と参照音声を置きます。Web UI（`run.bat`）から作成・編集できます。

> ⚠️ **同梱ボイスについて**: このリポジトリに同梱されるボイスは `noa`・`man`・`preset_cool`・`preset_soft`（いずれも自作）です。あなたがクローン作成した（参照音声に第三者の録音を使った）ボイスを追加して再配布する場合は、各自で権利関係を確認してください。

### ボイスの削除とゴミ箱 🗑

ボイスを消しても**すぐには完全に削除されません**。`voices_trash/` フォルダ（プロジェクト直下）に **30日間**保管され、その後は自動で完全に削除されます。30日以内なら元に戻せます。

- **入口**: トレイの「⚙️ 読み上げ設定」を開き、「**ボイスの整理**」（折りたたみ）を開きます。ボイスの一覧（絞り込みつき）の 🗑 で削除、「ゴミ箱」タブの「↩ 元に戻す」で復元できます。Voice Studio の「このボイスを削除」も同じゴミ箱に入ります。
- **消せないボイス**: 同梱ボイス（`noa`・`man`・`preset_cool`・`preset_soft`）と、**いま読み上げに使っているボイス**。一覧に灰色で理由つきで表示されます。
- **元に戻す時**: 同名のボイスが既にあれば「`名前_復元`」の名前で戻します。
- **完全削除のタイミング**: 保管期限（30日）を過ぎたものは、トレイの起動時と、ボイスを削除した時に自動で削除されます。
- ⚠️ `voices_trash/` はプロジェクトフォルダの中にあります。フォルダを入れ直したり `git clean` をしたりすると、ゴミ箱の中身も消えます。

---

## フォルダ構成（開発者向け）

コードは機能ごとにパッケージへ分類しています。エントリポイントと設定パス基準（`config.py`）はルート直下のままです。

```
engine/   TTS合成コア（irodori_v5_engine, remote_v5_engine, engine_control, audio_utils, models_catalog, emotion_emoji, text_utils）
voice/    ボイス管理（voice_manager, voice_creation, preset_manager）
ui/       Voice Studio のUI部品（mascot, ui_voice_create/）
daemon/   読み上げデーモン
batch/    セリフ一括生成
conf/     設定・読み辞書（settings.json※ / settings.default.json / reading_dict.json）
tests/    テスト
logs/     実行ログ（daemon.log＝読み上げ daemon の出力。git 管理外）
assets/ docs/ voices/ presets/   素材・データ
```

ルート直下の `.py` はエントリポイント（`app.py` / `tray.py` / `noa_tts_daemon.py` / `noa_launcher.py` / `tts_api_window.py` / `webview_window.py` / `download_models.py`）と、全体が参照する基盤（`config.py`）です。`bat`・`NoaTTS.exe` はこれらをファイル名で起動するため、移動していません。

> ※ `conf/settings.json` は初回起動時に `conf/settings.default.json` からコピー生成され、以後ユーザー設定で書き換わるため git 管理外です。

---

## 更新履歴

変更点は [CHANGELOG.md](CHANGELOG.md) を参照してください。最新版は **v2.0.1** です。直近の変更は[最近の更新](#whats-new)にまとめています。

---

## ライセンス

本アプリのコードは [MIT License](LICENSE) で配布します。
使用する TTS モデルや同梱ボイスのライセンスは、各提供元の条項に従います。

- **Irodori-TTS** — コード・モデルともに **MIT ライセンス**で、**商用利用が可能**です（[コード](https://github.com/Aratako/Irodori-TTS) / モデルカード: [Irodori-TTS-v5-Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small)・[Irodori-TTS-v5-Small-MF](https://huggingface.co/Aratako/Irodori-TTS-v5-Small-MF)）。
  ただし、**本人の同意なく実在の人物（声優・有名人など）の声をクローンすること、ディープフェイクや誤情報の作成は禁止**されています。

> ⚠️ 最終的な利用可否（商用を含む）は、使用するモデル・参照したクローン元の音声・各依存コンポーネントのライセンスを **ご自身で確認のうえ判断してください**。本プロジェクトはこれらの利用結果について責任を負いません。
