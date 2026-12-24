[![Release](https://img.shields.io/github/v/release/cutetora/NoaTTS?color=ff69b4)](https://github.com/cutetora/NoaTTS/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/cutetora/NoaTTS/total?color=success)](https://github.com/cutetora/NoaTTS/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows-0078D6)](#)
[![Engine](https://img.shields.io/badge/engine-Irodori--TTS%20v5-8A2BE2)](#)

<div align="left">
  <img src="https://count.getloli.com/get/@cutetora-noatts?theme=moebooru" alt="visitors" height="32">
</div>

[日本語](README.md) | [English](README.en.md) | **中文**

> ℹ️ 中文版可能不是最新内容。**最新信息请以[日本語版](README.md)为准**（英文版亦会同步更新）。

# NoaTTS

### 无需 Python 和命令行就能使用 Irodori-TTS 的 Windows 应用。
> 🙏 语音合成模型使用 [**Irodori-TTS**](https://github.com/Aratako/Irodori-TTS)（Aratako 氏）的 v5。
> **NoaTTS 是让它"更易用"的应用。**

**用你喜欢的声音让角色开口说话的本地日语 TTS。** 输入文本，就能用你制作的声音读出来。
**运行完全在你自己的电脑上完成**（生成的音频不会发送到外部）。
复杂的设置，会由吉祥物「诺亚（Noa）」在画面上为你引导。

<p align="center"><img src="assets/mascot.png" alt="吉祥物 诺亚" height="150"></p>

> ✅ **30 秒「能否使用」自检**：你的电脑上是否配有 **NVIDIA（GeForce / RTX）显卡**（VRAM 6GB 以上）？
> 若有，多半能运行。若没有（例如仅有笔记本的集成显卡等），很遗憾将无法运行。
> 操作系统推荐 **Windows**。**仅首次准备时需要联网**（此后可离线运行）。

<a id="whats-new"></a>

## 🆕 最近更新

| 版本 | 主要内容 |
|---|---|
| **v2.0.3** | **减少短开头的读错**（60 字以内默认不分句、一口气读完）／可在设置标签页选择朗读方式 |
| **v2.0.2** | 新增**「台本」页面**：可以逐行试听着制作台本，还能从台词中途改变说话方式（原来的批量生成标签页已合并到这里）／声音制作重组为 3 个标签页／**内置声音增至 5 个**／让 AI 说话的提示词／可在设置标签页释放 VRAM |
| **v2.0.1** | 朗读在启动途中停止时，托盘会发出通知。修复了开发用文件夹中的 `NoaTTS.exe` 以旧版 Python 启动的问题 |
| **v2.0.0** | **改为仅用 Irodori-TTS v5 运行**。朗读更快了（每句约 1 秒），音色设计也可用 v5 制作。移除了 Qwen3-TTS・Irodori v3・轻量模式（[说明](#irodori-v5)・[从 v1 更新的注意事项](#upgrade-v2)） |
| **v1.4.2** | 整理 README（新增本节与「音色设计 → 克隆声卡」的说明） |
| **v1.4.1** | 支持用安装程序**原地更新**。应用运行中也可更新，已创建的声音、设置、读音词典的追加内容都会保留 |
| **v1.4.0** | **把设计出的声音直接保存为克隆声卡**（[说明](#design-to-clone)）／**声音整理（回收站）**／统一朗读 API 的选项 |

详情请见 [CHANGELOG.md](CHANGELOG.md) 与 [Releases](https://github.com/cutetora/NoaTTS/releases)。

> **更新方法**
> - **安装程序版**：直接运行新的 `NoaTTS-Setup.exe` 即可（应用可以保持运行）。声音与设置会保留。
> - **便携 ZIP 版**：退出应用后，**覆盖解压**到现有文件夹。声音与设置会保留。若你在读音词典（`conf/reading_dict.json`）中添加过内容，请先备份（会被覆盖）。
>   **从 v1 更新到 v2 时请不要覆盖解压**（见下方注意事项）。

<a id="upgrade-v2"></a>

> **⚠️ 从 v1 更新到 v2.0.0**
> - 随附的 Python 从 3.11 改为 3.12。**首次启动时会重新安装库（约 4GB）和模型（约 4.5GB）。**
> - **安装程序版**直接运行 `NoaTTS-Setup.exe` 即可，会自动删除旧的 Python 后重新安装。
> - **ZIP 版**请**解压到新的文件夹**，再从旧文件夹复制 `voices\` 和 `conf\settings.json`（以及添加过内容的 `conf\reading_dict.json`）。覆盖解压会混入旧的库，导致无法启动。
> - **用音色设计制作的声音，会以声卡的样本音频（`sample.wav`）为参考来朗读。** 没有样本音频的设计声音，请在 Voice Studio 中重新制作（克隆的声音可直接使用）。
> - 用 Qwen3-TTS 的「自定义音色」制作的声音，说话者的指定不再生效，每次朗读都会变成不同的声音。如有需要，请用克隆重新制作。
> - v1 下载的模型（Irodori v3・Qwen3）已不再使用。若在意磁盘空间，请从 Hugging Face 的缓存（默认为 `%USERPROFILE%\.cache\huggingface\hub`）中删除 `models--Aratako--Irodori-TTS-500M-v3`・`models--Aratako--Irodori-TTS-600M-v3-VoiceDesign`・`models--Qwen--*`・`models--kizuna-intelligence--*`。

## 🔊 先听听看（音声样本・点击播放）

🎀 **诺亚** — 明朗活泼的辅助角色（按 ▶ 播放）

https://github.com/user-attachments/assets/a0c556e4-ef7d-4d99-a997-6905e4ffd74f

| 样本 | 内容 |
|---|---|
| 🎀 **女声・标准** | [诺亚的声音](assets/screenshots/samples/01_standard_noa.mp3?raw=1) — 明朗活泼的辅助角色 |
| 🧭 **男声・标准** | [男声「man」](assets/screenshots/samples/01_standard_male_man.mp3?raw=1) — 爽朗而爱挖苦的冒险家风格 |
| 😊 **情感（用同一声音！）** | [含笑](assets/screenshots/samples/02_emotion_warai.mp3?raw=1)・[愤怒](assets/screenshots/samples/03_emotion_okori.mp3?raw=1)・[哭泣](assets/screenshots/samples/04_emotion_naki.mp3?raw=1)・[颤抖声](assets/screenshots/samples/05_emotion_furue.mp3?raw=1) |
| 🎭 **语音克隆** | [原始声音（Before）](assets/screenshots/samples/clone_before_tsukuyomi.mp3?raw=1) → [复制的声音（After）](assets/screenshots/samples/clone_after_1.mp3?raw=1) — 用数秒的音频重现声音 |

> 📌 克隆的参考音频使用了「月读酱（Tsukuyomi-chan）的样本语音」（以介绍软件为目的刊载）。
> 　使用素材：月读酱的样本语音 <https://tyc.rei-yumesaki.net/material/voice/sample-voice/>

## 能做什么

### 🎨 可以制作喜欢的声音（2 种方式）
| 方式 | 适合这样的人 | 简易度 |
|---|---|---|
| **语音克隆** | 想用手头 **3〜10 秒的音频** 来重现那个声音 | ★★★ |
| **音色设计** | 想根据「声音描述」的文字做出想要的声音质感 | ★★（目前推荐） |

> 制作好的声音可作为「声卡（Voice Card）」保存与切换。
> （商用与克隆的注意事项请参阅[许可证](#许可证)）
>
> 🛠 辅助制作的功能：即使参考音频中带有 BGM，也可通过 **BGM 去除（Demucs）** 提取人声／
> 保存后的声音可通过 **5 个 seed 探索**挑选说话方式，并以**喜怒哀乐试听**来确认情感的呈现。

![Voice Studio](assets/screenshots/voice-studio.png)

> 保存后的声音，可在「保存した声を調整」（调整已保存的声音）中调整语速、说话方式等并试听。
> ![音色微调](assets/screenshots/voice-tuning.png)

<a id="design-to-clone"></a>

### 把根据描述做出的声音保存并固定

音色设计可以根据「声音描述」做出喜欢的声音，但**每次生成声音都会略有波动**。
选出满意的样本并保存，声卡就会以该音频作为参考音频，无论念什么台词都不会走样。

```mermaid
flowchart LR
  A["① 写声音描述<br/>(音色设计)"] --> B["② 生成 5 个样本<br/>(seed 各不相同)"]
  B --> C["③ 用「この声にする」选择"]
  C --> F["④ 选择说话方式（seed）"]
  F --> D["⑤「この声を保存」（保存这个声音）"]
  D --> E["完成：声音被固定的声卡"]
```

**步骤**（Voice Studio →「ボイス作成」→「説明から作る（デザイン）」（根据描述制作）。应用界面为日文，括号内为界面上的原文）

1. 写好「声音描述」。测试文本保持简短即可。
2. 将生成数设为 **5**，点击生成按钮（サンプル生成）。试听 `seed=…` 各不相同的样本，选出最接近想象的一个。声音粗糙时会自动重新生成（每个样本最多 3 次），仍未改善则标注「⚠ ザラザラかも」（可能粗糙）。如果全部样本都有此标注，请修改声音描述的措辞。样本名称旁的标记（◎ きれい＝干净 ／ △ 少しザラつくかも＝可能略粗糙 ／ ⚠ ザラザラかも＝可能粗糙）是音质的参考（自动判断，可能有误；听起来没问题的话，直接使用即可）。**示范音频也会模仿所选声音的粗糙感**，因此选择干净的样本是捷径。
3. 点击该样本旁边的「**この声にする**」（使用这个声音）。
4. 在「② お手本にする音声を決める」（决定作为范本的音频）中，决定声卡模仿的音频。样本在 3〜10 秒之间时，保持「サンプルのまま」（使用样本）即可。样本较短时，点击「**お手本を作り直す**」（重新制作范本），会生成 3 条用该声音朗读约 7 秒句子的范本，试听后用「これにする」（用这个）选择。
5. 在「③ 言い方を選ぶ（seed）」（选择说话方式）中点击「**5 通り読ませる**」（朗读 5 种），会用与保存后的声卡相同的方式，以不同的 seed 朗读 5 条。用「これにする」选择喜欢的说话方式。不朗读时，使用制作范本时的 seed。
6. 在「名前」（名称）中输入名称，点击「**この声を保存**」（保存这个声音）。接着点击「保存した声を調整する」（调整已保存的声音），即可在选中该声音的状态下进入调整页面。

**声卡中保存的内容**

| 制作的内容 | 在声卡中 |
|---|---|
| 所选范本（或样本）的音频 | 参考音频（自动裁掉首尾静音） |
| 生成它时的文本 | 参考音频的文字稿 |
| 所选说话方式的 seed（未选择时，为制作范本时的 seed） | 声卡的 seed |
| 声音描述 | 声卡的说明（「ひとこと説明」留空时，显示在台本页面的声音列表中） |

v5 直接使用参考音频，所以保存后即可用于朗读。

**要点**
- 参考音频以 **3〜10 秒**为宜。超出范围会提示警告（仍可保存）。请调整「お手本の文」（范本文本）的长度后重新制作。
- 在「5 通り読ませる」中听到的说话方式，与保存后的声卡朗读同一句话时完全相同。seed 固定的是同一句话的说话方式，换一句话时说话方式会不同。
- 范本是模仿样本制作的，声音会与原样本略有不同。
- 选定声音之后，如果保持描述不变、只加长测试文本重新生成，即使 seed 相同也可能变成另一个声音。需要更长的音频时，请制作范本。
- 存在同名声音时，会中止保存并确认。勾选「同じ名前の声に上書きする」（覆盖同名声音）后再点一次即可替换。保存失败时会恢复原声卡，且每次保存后勾选都会取消。
- v2.0.1 及之前的「キャラカード保存」和「クローンカードとして保存」两个按钮，现已合并为这一个保存。之前制作的声卡，两种都可以照常使用。
- 决定音色的是**参考音频**。克隆的 seed 只固定语调的波动，所以沿用 seed 并不能单独决定音色。

也可以手动完成：下载样本，放入「音声から作る（クローン）」（根据音频制作）标签的「参考音频」（参照音声），再「クローン生成」（生成克隆）→「この声を保存」（保存这个声音）。

### 🥺 可以注入情感
只需**按下「哭泣」「耳语」「压抑的愤怒」等说话方式按钮**，**声音保持不变，即可改变说话方式**（[说话方式](#emotion-emoji)）。按钮会填入描述声音状态的日语句子，也可以自己补写。
哭泣、愤怒、含笑、低语、快速说话等。可以为角色台词添加表情。

### 📄 逐行试听，把剧本变成音频
粘贴文字或读取 **CSV/Excel 剧本**，为每个角色选择声音后**一次生成**。只重做不满意的行。

![剧本页面](assets/screenshots/script-page.png)

> 也可以切换到像 Excel 一样编辑的「表」。详见[剧本页面](#script)。
> ![剧本页面的表格](assets/screenshots/script-sheet.png)

### 🔔 让制作好的声音成为「常驻朗读员」
常驻系统托盘，只要发送文本就会读出来。用于提示作业完成等通知很方便。
也可以从其他应用或脚本调用（**[兼容 OpenAI TTS API](#http-api)**、完全本地运行／无需 API 密钥／面向进阶用户）。

![朗读设置](assets/screenshots/tts-settings.png)

> 测试朗读・说话方式按钮・API 用法都在此界面。
> ![测试朗读与 API](assets/screenshots/tts-api.png)

<a id="ai"></a>

### 🤖 让 Claude、GPT 等 AI 开口说话
把下面的文字贴给 AI，它就会**用你选择的声音朗读回复的要点**。适合用声音提示作业完成。

1. 让 NoaTTS 保持在托盘中运行。
2. 复制下面的文字并发送给 AI（也可以从托盘右键菜单的「🤖 AI連携」或 Voice Studio 的「AI連携」标签复制）。文字是日文，因为 NoaTTS 朗读日语，AI 可以直接理解。
3. 如果 AI 询问是否允许执行命令，请确认发送目标是 `127.0.0.1`（你自己的电脑）后允许。
4. 听到「つながりました」（已连接）就完成了。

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

| AI | 能否使用 | 想让它一直朗读时，把文字写在哪里 |
|---|---|---|
| Claude Code | ○ | `CLAUDE.md` |
| Codex（GPT） | ○ | `AGENTS.md` |
| Gemini CLI | ○ | `GEMINI.md` |
| Cursor 等能在电脑上执行命令的 AI | ○ | 各自的规则设置 |
| 浏览器或手机上的 ChatGPT / Claude / Gemini | ✕ | 无法连接到你电脑中的 NoaTTS |

> 💡 Codex 可能在禁止网络通信的状态下运行。如果没有声音，请允许它向 `127.0.0.1:7870` 发送。
> 如果应用可以选择 OpenAI API 来朗读，也可以不用这段文字，直接[更换连接地址](#http-api)。

<a id="irodori-v5"></a>

### ⚡ Irodori-TTS v5（v2.0.0 起）
朗读与 Voice Studio 都用 [Irodori-TTS](https://github.com/Aratako/Irodori-TTS) v5 生成。

- **快** — 朗读使用官方高速版 [Irodori-TTS-v5-Small-MF](https://huggingface.co/Aratako/Irodori-TTS-v5-Small-MF)。生成一句约 0.7〜1.1 秒（RTX 5090 实测）。
- **共用一个模型** — Voice Studio 的生成（克隆・试听・调音・剧本）交由朗读守护进程（daemon）处理。由于使用同一个模型，VRAM 不会增加。相应地，**使用 Voice Studio 时也需要朗读守护进程在运行**（从托盘启动会同时启动两者）。
- **音色设计** — 仅在根据描述文设计声音时，加载原始模型 [Irodori-TTS-v5-Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small)（高速版无法读取声音描述）。首次需约 1 分钟（下载约 4.5GB 并加载），使用期间额外占用约 4.5GB 显存。最后一次使用 3 分钟后自动卸载。
- **设计声音的朗读** — 高速版以声卡的样本音频（`sample.wav`）为参考来朗读。没有样本音频的设计声音无法朗读。
- **说话方式** — 用描述声音状态的日语句子（Style caption）改变说话方式。v5 不用表情符号做控制，NoaTTS 会去掉文中的情感表情符号，换成意思相近的句子（[说话方式](#emotion-emoji)）。
- 仅支持日语。v5 的音频按上游默认带有水印（SilentCipher）。

---

<a id="use-cases"></a>

## 使用示例与推荐用法

### 可以用来做什么

| 用途 | 做法 |
|---|---|
| **用声音得知 AI 的回复和作业完成** | [把一段文字贴给 AI](#ai) 即可，不看屏幕也知道已经完成 |
| **得知长时间处理的结束**（视频导出、构建、下载等） | 在脚本最后加上[一行朗读命令](#http-api) |
| **视频旁白、解说** | 在 Voice Studio 的「台本」（剧本）中逐行试听，只重做不满意的行 |
| **游戏或广播剧的临时配音** | 在 Excel 剧本中写好每行的文件名，在[剧本页面](#script)一次导出 |
| **检查自己写的文章** | 贴到托盘「読み上げ設定」（朗读设置）的「テスト読み上げ」（测试朗读）里听，更容易发现拗口和写错的地方 |
| **制作原创角色的声音** | 用声音设计的「🎲 説明を作る」找灵感，再把喜欢的声音[保存并固定](#design-to-clone) |
| **替换使用 OpenAI 语音 API 的应用的声音** | 把连接地址[改为 NoaTTS](#http-api)（仅限可以更改地址的应用） |

### 推荐用法

- **把喜欢的声音保存并固定。** 根据描述制作的声音每次都不同。保存后，声卡会以该音频为参考来朗读，所有台词就会是同一个声音。
- **参考音频用 3～10 秒、只有一个人的声音。** 音乐、杂音、混响越少，效果越好。
- **说话方式先用按钮。** 先按「囁く」（低语）、「静かな怒り」（安静的愤怒）等试听，不够的地方再自己补充文字。
- **读错时改写成平假名，或加入读音词典。** 常用的名字可以写进 `conf/reading_dict.json`。
- **「え、本当か？」这类短开头读得走样时，请确认「設定」标签页的「読み方」是「読み間違いを減らす」（减少读错）。** 「メモリを節約」（节省显存）在朗读期间少占约 0.7GB VRAM，但短开头更容易走样。
- **玩游戏或生成图像时，先进行模型退避。** 从托盘腾出 VRAM，需要时再恢复。在 Voice Studio 的「設定」标签页中，可以不停止朗读程序，只卸载模型。

### 或许还能做到这些

> 以下只是设想，**没有经过验证，不保证能做到。** 有些需要其他软件或自己编写程序。

- **朗读直播评论** — 用能获取评论的工具发送到朗读 API
- **自制 AI 角色的声音** — 让聊天 AI 的回复按角色用不同的声音朗读
- **AI 之间的对话** — 给多个 AI 分配不同的声音，让它们对话
- **在语音聊天或 VR 中说话** — 用虚拟音频设备把朗读声送到麦克风输入
- **日程和传感器提醒** — 从任务计划程序或智能家居工具用声音通知时间和事件
- **制作听力教材** — 把想记住的句子或题目批量转成音频

如果发现了有趣的用法，欢迎在 [Issues](https://github.com/cutetora/NoaTTS/issues) 告诉我们。

> ⚠️ 模仿真人的声音前，请先取得本人许可。公开或商用之前，也请确认许可证一节。

---

## 技术特点

- **TTS 引擎** — [Irodori-TTS](https://github.com/Aratako/Irodori-TTS) v5（朗读用高速版 MF，音色设计用原始模型）
- **VRAM 常驻守护进程** — 首次加载后即可零等待读出（约 4.3GB）。Voice Studio 也使用同一个模型
- **模型退避** — 用托盘的「💤 モデル退避」（模型退避）即可腾出 VRAM。方便与图像生成、游戏等吃资源的应用交替使用在「設定」标签页中，可在朗读程序保持运行的情况下只卸载模型（下次使用时重新加载）
- **三条输入通道** — HTTP API / 文件监视 / Windows 命名管道（named pipe）

---

## 运行环境

> 推荐 Windows（开发与验证环境）。命名管道（named pipe）通道仅限 Windows，但 **HTTP API / 文件监视通道在 Mac / Linux 上也能运行（设计如此）**（v1.1.0〜・Mac/Linux 未经验证）。GPU 以 NVIDIA + CUDA 为前提（仅靠 CPU 运行并不实用）。

**最低配置**（读出，以及用克隆制作声音）
→ Windows 10/11 (64bit) ／ NVIDIA GPU **VRAM 6GB**（实际占用约 4.3GB，启动时约 4.6GB）／ RAM 8GB ／ SSD 剩余 20GB

**推荐配置**（也使用音色设计）
→ Windows 11 ／ NVIDIA RTX 系 **VRAM 10GB〜**（读出约 4.3GB ＋ 音色设计期间约 4.5GB）／ RAM 16GB〜 ／ SSD 剩余 30GB〜

| 项目 | 最低 | 推荐 |
|---|---|---|
| OS | Windows 10 / 11 (64bit) | Windows 11 (64bit) |
| GPU | NVIDIA（支持 CUDA）／VRAM 6GB〜 | NVIDIA RTX 系／VRAM 10GB〜 |
| 驱动 | 支持 CUDA 12.6 及以上的 NVIDIA 驱动 | 最新的 NVIDIA 驱动（RTX 50 系必须支持 CUDA 12.8 及以上） |
| 内存 (RAM) | 8GB | 16GB〜 |
| 存储 | SSD 剩余 20GB〜 | SSD 剩余 30GB〜 |
| Python | 3.12 | 3.12 |
| PyTorch | torch 2.10 系的 CUDA 版 | 实测: torch 2.10.0+cu128 / CUDA 12.8 |

> ⚠️ **VRAM 实测值**（PyTorch 占用的峰值；CUDA 运行时另占数百 MB）
>
> | 用法 | VRAM |
> |---|---|
> | 读出（含 Voice Studio 的克隆・试听・剧本） | **约 4.3GB**（启动时约 4.6GB） |
> | ＋ 音色设计期间（原始模型） | ＋约 4.5GB（3 分钟未使用则自动卸载） |
> | ＋ [听写检查](#script)期间（Whisper） | ＋约 2.2GB（3 分钟未使用则自动卸载） |
>
> CUDA 由首次设置（`setup.bat` 也一样）自动检测并安装匹配的 PyTorch（cu128 / cu126。GTX 10 系等较旧的 GPU 使用 cu126）。

---

## 获取方式

按使用需求分两种。**如果只是想正常使用，「便携版」轻松得多。**

### A. 便携版（推荐・无需 Python 与 CUDA）

[**下载最新发行版**](https://github.com/cutetora/NoaTTS/releases/latest) → 从 **Assets** 下载使用。

| 形式 | 步骤 | 适合 |
|---|---|---|
| **安装程序** `NoaTTS-Setup.exe` | 双击安装 → 从桌面的 `NoaTTS` 启动 | 最常见 |
| **ZIP** `NoaTTS-portable-THIN.zip` | 解压 → 双击 `NoaTTS.exe` | 想解压后直接使用的人 |

- **仅首次启动时**，会**自动下载**适配你 GPU 的 PyTorch（自动检测 CUDA）和 TTS 模型（合计约 8.5GB・数分钟起，需要联网）。第二次起即可立即启动。
- **只需要 NVIDIA GPU ＋ 最新驱动即可。** 无需自己安装 Python 或 CUDA Toolkit。
- 首次设置完成后，会**自动打开 Voice Studio**（声音制作 UI）作为教程引导。

### B. 从源码（面向开发者・需自备 git + Python）

- **ZIP**: 通过绿色「Code」→「Download ZIP」获取 main 的最新版。
- **git clone**:
  ```bash
  git clone https://github.com/cutetora/NoaTTS.git
  ```

> 此方式需按下方「安装设置」自行安装 Python 3.12 / PyTorch。`setup.bat`（winget 环境）也能自动安装 git / Python。

---

## 安装设置（从源码使用时）

> 💡 **如果想一键使用，请用上面的「A. 便携版」**（`NoaTTS-Setup.exe` / ZIP）。无需 Python 与 CUDA。
>
> 以下是**面向从源码运行的开发者**的步骤。**前提是自行安装 Python 3.12 与支持 CUDA 的 PyTorch**（由于 PyTorch 依赖于环境的 CUDA 版本，便携版会在首次启动时自动安装）。

### 简单: `setup.bat`（面向 winget 环境）

**双击 `setup.bat`** 会自动完成以下事项:

1. 用 winget 安装 `git` / `Python 3.12`（若没有）
2. 创建 `venv`（虚拟环境）
3. 安装与 GPU 匹配的 CUDA 版 PyTorch（2.10 系）
4. 固定 PyTorch 的版本，安装 `requirements.txt` 中的依赖
5. **预先下载 TTS 模型**（数 GB・数分钟。在此处下载，使首次启动更快）

> ⚠️ `setup.bat` 会**自动检查 NVIDIA GPU，并自动检测 GPU 的 CUDA 版本**，安装匹配的 PyTorch（在 cu128 / cu126 中自动选择）。若有 winget，也会自动安装 git / Python。在没有 winget 的环境中，请先手动安装 git / Python 后再执行。

完成后用 `run_tray.bat`（或 `NoaTTS.exe`）启动。若存在 `venv`（或 `.venv`），各 bat / exe 会自动使用它。模型在 setup 时已获取，启动后即可使用。

### 手动安装设置

需要 Python 3.12（Irodori-TTS v5 的要求）。**先安装 PyTorch，再**安装依赖。
若有 [uv](https://docs.astral.sh/uv/)，可用 `pwsh scripts/setup_dev_env.ps1` 一并完成以下步骤，并创建 `.venv`。

1. 安装 **Python 3.12**（使其可通过 `py -3.12` 调用）。
2. 安装 **支持 CUDA 的 PyTorch 2.10 系**与 torchcodec。
   ```bash
   pip install "torch>=2.10,<2.11" "torchaudio>=2.10,<2.11" --index-url https://download.pytorch.org/whl/cu128
   pip install "torchcodec>=0.10,<0.11"
   ```
3. 安装其余依赖（由于要从 GitHub 获取 TTS 引擎，**需要 git**）。
   irodori-tts 只指定了 `torch>=2.10`，因此要**固定为已安装的 torch 版本**再安装（不固定的话会被 CPU 版的 torch 覆盖）。`python install_deps.py cu128` 可一并完成 2・3。

```bash
pip freeze | findstr /b "torch" > torch-constraints.txt
pip install -r requirements.txt -c torch-constraints.txt
```

4. （可选）预先下载模型可使首次启动更快。若省略，则会在首次启动时自动获取。

```bash
python download_models.py
```

---

## 启动方法

根据用途分 4 种。日常使用 **双击 `NoaTTS.exe`** 最轻松。

| 想做的事 | 启动方法 | 说明 |
|---|---|---|
| 日常使用（推荐） | **双击 `NoaTTS.exe`** | 带图标、不弹黑窗即可启动托盘常驻的启动器（内部与 `run_tray.bat` 同样是托盘启动） |
| 托盘常驻（bat 版） | `run_tray.bat` | 一并启动托盘图标 + Web UI + 守护进程管理 |
| 仅使用读出 | `python noa_tts_daemon.py` | 守护进程单体。会启动 HTTP API(:7870)・文件监视・pipe |
| 仅声音制作 Web UI | `run.bat` | Gradio 的 Voice Studio(:7860)。生成交由朗读守护进程处理，因此也要启动守护进程 |

托盘常驻后的操作:

- **点击托盘图标** → 打开 Voice Studio（Web UI）
- **右键点击托盘图标** → 读出设置・声音选择・模型退避等菜单
- **朗读无法启动时** → 托盘会发出通知，原因记录在 `logs\daemon.log`（v2.0.1 起）

守护进程的声音用 `--voice <名称>` 指定（默认是 `noa`）。随附的声音有 `noa`、`man`、`man_soft`、`preset_cool`、`preset_soft`，
其他声音请从 Web UI 自行制作。

```bash
python noa_tts_daemon.py --voice noa
```

> `NoaTTS.exe` 是用 PyInstaller 构建 `noa_launcher.py` 而成。若要自行重新构建:
> ```bash
> py -3.12 -m PyInstaller --onefile --noconsole --icon assets/noa.ico --name NoaTTS noa_launcher.py
> ```

---

## HTTP API

> 🧩 **面向开发者：** **兼容 OpenAI TTS API**（`/v1/audio/speech`）。**只需替换**现有 OpenAI-TTS 客户端的**基础 URL** 即可使用。**完全本地运行・无需 API 密钥・无按量计费・音频不会发送到外部。**

守护进程运行中，在浏览器打开 `http://127.0.0.1:7870/` 会出现控制面板。

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/say` | 读出正文（纯文本 or JSON）。即使开关为 OFF 也必定读出 |
| `POST` | `/say_wav` | 返回合成的 WAV（不播放）。想在客户端侧播放时使用 |
| `POST` | `/say_dialogue` | 切换声音连续读出多个角色的对话（`{"segments":[{"voice","text","speed?","caption?"},…]}`） |
| `POST` | `/v1/audio/speech` | **兼容 OpenAI TTS API**。可从现有 OpenAI-TTS 客户端替换使用 |
| `POST` | `/stop` | 中断读出 |
| `POST` | `/voice` | 切换声音（`{"name": "..."}`） |
| `POST` | `/speed` | 修改语速（`{"speed": 1.0}`） |
| `POST` | `/gap` | 句间静音（秒）。持久化到 `gap.txt` |
| `POST` | `/nosplit` | 字数不超过此值则不进行分句（默认 60，0 为始终按句分开）。持久化到 `nosplit.txt` |
| `POST` | `/firstcut` | 第 1 句的提前截断目标字数（默认 0 = 禁用）。持久化到 `firstcut.txt` |
| `POST` | `/pause` | 音频内停顿上限（秒，0 为不加工）。持久化到 `pause.txt` |
| `GET`·`POST` | `/model` | 查询／切换所使用的模型 |
| `GET`·`POST` | `/cache` | 查询音频缓存／开关 ON/OFF／清除（`{"action":"clear"}`） |
| `POST` | `/toggle` | 切换自动读出（`tts_auto.flag`） |
| `GET`  | `/vram` | VRAM 使用状况（整体／NoaTTS／空闲） |
| `POST` | `/unload` | 从 VRAM 卸载模型。无正文时只卸载音色设计用模型，`{"all":true}` 时连朗读用模型也卸载（下次朗读时重新加载）。朗读或生成过程中返回 409 |
| `POST` | `/quit` | 结束守护进程 |
| `GET`  | `/health` | 运行状态（声音・语速・各调整值・模型・VRAM 中已加载的模型 `loaded` 等的 JSON） |
| `GET`  | `/voices` | 可加载的声音一览（可用于 `voice` 指定的名称） |

> 🔧 **输出格式**：`/say_wav` 返回的 WAV 为 **24 kHz / 单声道 / 16-bit PCM**。`/v1/audio/speech` 可通过 `response_format` 选择 `wav` / `mp3` / `flac` / `ogg` / `opus` / `aac` / `pcm`（均为 24 kHz・单声道系）。
> 请求中的文本项，**独自 API 为 `text`**，**OpenAI 兼容为 `input`**（无需 `Authorization` 头・即使发送也会被忽略）。

#### 读出选项（所有端点通用）

`voice` / `speed` / `caption` / `cache` 在 4 个读出类端点上使用**相同的键名和含义**。指定的值**仅对该次请求有效**，当前声音和已保存的设置不会改变。

| 选项 | 含义 | `/say` | `/say_wav` | `/say_dialogue` | `/v1/audio/speech` |
|---|---|:-:|:-:|:-:|:-:|
| `voice` | 仅本次用另一张声音卡来读（`GET /voices` 中的名称，不区分大小写） | ✓ | ✓ | ✓ 每段＋整体默认值 | ✓ |
| `speed` | 语速倍率（限制在 0.25〜4.0；`0` 表示未指定→使用声音卡的语速） | ✓ | ✓ | ✓ 每段＋整体默认值 | ✓ |
| `caption` | 覆盖情感・说话方式（作为 v5 的 Style caption 传入）。省略＝声音的默认值，`""`＝无情感 | ✓ | ✓ | ✓ 每段＋整体默认值 | ✓ |
| `cache` | 是否使用音频缓存（`true`/`false`）。省略＝遵循守护进程的默认值 | ✓ | ✓ | ✓ 仅整体 | ✓ |
| `volume` | 播放音量（0.0〜1.0）。**之后的读出也会保持** | ✓ | −（不播放） | ✓ 仅整体 | −（不播放） |

- 仅正文的键不同：`/say`・`/say_wav` 为 `text`，`/say_dialogue` 为 `segments[].text`，`/v1/audio/speech` 为 `input`。
- **非法值返回 400**（不存在的 `voice`、非数值的 `speed`、不是 `true`/`false` 的 `cache` 等）。错误格式：`/say` 系为 `{"ok":false,"error":"…"}`，`/v1` 为 OpenAI 格式 `{"error":{"message":"…"}}`。
- 只有 `/v1/audio/speech` 对不存在的 `voice`（如 OpenAI 的 `alloy`）**不报错**，而是用当前声音读出（以便现有 OpenAI 客户端直接可用）。
- `GET /voices` 与 `voice` 指定使用同一规则（含 `config.json` 或 `config.default.json` 的文件夹），因此列表中的名称都可以指定。

> ⚠️ **与旧版本的差异**
> - `/say_dialogue` 的 `caption: ""` 现在表示「无情感」，而不是「声音的默认情感」（与 `/say` 统一）。想遵循默认值时，省略 `caption` 或使用 `null`。
> - `/say` 的 `caption: null` 现在表示「声音的默认情感」（以前表示「无情感」，请改用 `""`）。
> - `cache: null` 现在表示「未指定（遵循守护进程的默认值）」，而不是 OFF。省略 `cache` 时，`/say_wav` 与 `/v1/audio/speech` 也遵循守护进程的默认值（`tts_cache.flag`），启用缓存时它们的合成结果也会保存到 `cache/`。
> - `speed` 被限制在 0.25〜4.0，非数值时返回 400 而不是 500。
> - `/say` 中非法的 `volume` 现在返回 400，而不是被忽略。
> - `/say_dialogue` 顶层的 `voice` / `speed` / `caption` 以前被忽略，现在作为所有片段的默认值生效。`cache` / `volume` 不能按片段指定（写了也不会报错，会被忽略）。

> 💾 **音频缓存**：相同的「文本 ＋ 声音 ＋ 语速 ＋ 情感」组合，会复用已合成的 WAV 并即时返回。可通过 `tts_cache.flag` 或 `POST /cache {"enabled":true}` 启用。

### 兼容 OpenAI TTS API（`/v1/audio/speech`）

从现有的 OpenAI Text-to-Speech 客户端，只需把基础 URL 指向 `http://127.0.0.1:7870/v1` 即可替换为 NoaTTS。`voice` 填写 NoaTTS 的声卡名称，`response_format` 支持 **`wav` / `mp3` / `flac` / `ogg` / `opus` / `aac` / `pcm`**（环境中没有对应编码器的格式会回退为 `wav`）。

```bash
curl http://127.0.0.1:7870/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"input":"こんにちは、ノアです","voice":"noa","response_format":"wav"}' --output out.wav
```

示例:

```bash
# 纯文本
curl -X POST http://127.0.0.1:7870/say -d "テストです。聞こえていますか？"

# JSON（带音量・情感）
curl -X POST http://127.0.0.1:7870/say -H "Content-Type: application/json" \
  -d "{\"text\": \"おかえりなさい\", \"volume\": 0.8}"
```

表情符号、Markdown 符号、代码块在发送时会被自动移除（情感表情符号会保留）。

### 自动读出（文件监视）

在 `tts_auto.flag` 文件存在期间，只要 `_tts_say.txt` 的内容发生改写，就会自动读出。
适合从外部脚本「只需把文本写入文件」即可触发读出的场景。若没有该标志则会被忽略（HTTP / pipe 与标志无关，始终读出）。

---

<a id="emotion-emoji"></a>

## 说话方式

可以**在声音（参考音频）保持不变的前提下，只改变说话方式**。「話し方」（说话方式）按钮位于 Voice Studio 的「保存した声を調整」（已保存声音调整）和托盘的「読み上げ設定」（读出设置）。按下即填入描述声音状态的日语句子，再按一次则取消。

- 自己书写时，不要只写情感名称，把音高、语速、气息也写出来会更有效。「怒りを押し殺した低い声で、ゆっくり凄むように話している。」比「怒って」有效得多。
- 笑与惊讶在 v5 中不太明显。

### 情感表情符号（面向 API 与外部联动）

发送到 `/say` 等接口的文本中含有以下表情符号时，会换成同义的指示文传入。普通的装饰性表情符号会被移除。

| 表情符号 | 效果 | 表情符号 | 效果 |
|---|---|---|---|
| 😭 | 哭泣 | 🤭 | 含笑 |
| 😱 | 尖叫 | 😮‍💨 | 叹息・吐气 |
| 😠 | 愤怒 | 👂 | 低语 |
| 😰 | 慌乱 | 🌬️ | 喘不上气 |
| 🥺 | 颤抖声 | ⏩ / 🐢 | 快速 / 缓慢 |

> v5 不用表情符号做控制。NoaTTS 会去掉表情符号，换成与上表同义的日语指示文（Style caption）传入（重复相同的表情符号也只算 1 次）。在试听对比中，笑与怒没有明显体现出来。

---

<a id="script"></a>
<a id="batch"></a>

## 剧本页面

从 Voice Studio 的「台本」标签页打开。读取剧本、为每个角色选择声音，即可一次生成音频文件（用于视频、游戏的台词等）。点击左上角的「← Voice Studio へ戻る」可返回制作声音的页面。

1. **放入剧本** — 用「貼り付けて作る」粘贴 `ノア「やっほー」` 或 `ノア：やっほー` 形式的文字，或用「ファイルを開く」选择 CSV / Excel。第一次使用可以试试「見本」
2. **选择声音** — 在左侧的「配役」为每个角色选择声音。角色名与声音的组合会被记住，下一个剧本中同名角色会自动填入
3. **设置说话方式** — 选中一行，按右侧的按钮。也可以从台词中途改变
4. **一次生成** — 用右下角的按钮依次生成剩余的行。不满意的行可用「録り直す」（重录）或「3 本作って選ぶ」（生成 3 条再选）。之前的音频会保留，随时可以换回
5. **导出** — 「書き出す」会把每行的 WAV 和 `台本.csv` 放入 `output/<剧本名>/`。这个 CSV 之后可以再次打开。导出后会出现一个显示保存位置的小窗口，点「フォルダを開く」即可打开该文件夹。之后想再打开时，点「書き出す」右边的文件夹按钮

剧本会自动保存，但只能保留一个。打开另一个剧本之前，请先导出。

样本剧本（含填写示例）: [sample_script.xlsx](sample_script.xlsx)（Excel・推荐） / [sample_script.csv](sample_script.csv)（CSV）。两者都可在 Google 表格中打开。

剧本的列（顺序不限・按表头名自动识别）:

| 列 | 必填 | 说明 |
|---|---|---|
| `セリフ`（台词） | ○ | 要读出的正文 |
| `キャラ(性格)`（角色） | | 角色名。**相同字符串**的行属于同一角色，使用同一声音。留空则与上一行相同 |
| `ファイル名`（文件名） | | 导出的 WAV 名。留空则由编号和台词生成。`_` 与 `-` 以外的符号会被移除 |
| `セリフ仮名`（台词假名） | | 仅在读错时，用假名写出整句台词 |
| `感情`（情感） | | 情感（可选）。只写 喜 / 怒 / 哀 / 楽 一个字也可以，但声音几乎不变。用句子连发声方式一起写会明显得多，例如 `泣きながら、声を震わせて話している`（一边哭一边用颤抖的声音说话） |
| `Qwen3TTSシステムプロンプト`（Qwen3TTS 系统提示词） | | 说话方式・口吻的指示（可选，例如 `耳元で囁くように、ひそひそ声で話している`，在耳边低声细语）。会与声音卡片的默认情感、`感情` 列拼接，作为 v5 的 Style caption 传入。对克隆和设计的声音都有效（为兼容已有剧本，列名保留 v1 的写法） |
| `おすすめ`（推荐） | | 填入 `★` 作为采用候选标记。可用画面上的「採用候補」只显示这些行 |
| `ID` | | 不使用。最左列以 `■` 开头的行会作为分隔标题跳过 |

### 听写检查（聞き取りチェック）

打开右下角的「聞き取りチェック」再一次生成，就会**用 Whisper 听写生成的声音并与台词比对**。差别很大时会更换 seed **重做，最多 3 条**，仍然不同的行会标上「直す」（需修改）。听写结果显示在台词下方。之后再打开，也可以检查已有的音频。

- 能发现的是**较大的差别**：变成了别的话、中途断掉、重复同一句、没有声音
- ⚠️ **汉字读音的错误几乎发现不了**，因为 Whisper 会写成意思通顺的汉字。正确的音频也可能被标记。最后请用耳朵确认
- 第一次使用会下载约 1.6GB。使用时另占约 2.2GB VRAM，3 分钟不用就会释放，只留约 0.5GB（关闭 Voice Studio 后全部释放）

---

## 设置标签页

可在 Voice Studio 的「設定」（设置）标签页中更改的内容。

| 区块 | 功能 |
|---|---|
| グラボのメモリ（VRAM）を空ける（腾出显存） | 查看当前已加载的模型，并立即卸载。「ボイス作成・台本の分を外す」卸载音色设计用模型和听写检查用的 Whisper；「読み上げ用も外す（全部）」连朗读用模型也卸载。还可以更改不使用时自动卸载前的秒数 |
| 読み上げの調整（朗读调整） | **読み方（朗读方式）**：「読み間違いを減らす」（减少读错）或「メモリを節約」（节省显存）；以及句与句之间的间隔、结尾的留白、句内停顿的上限、不分句一口气读完的字数、长句开头的提前切分、相同句子的音频复用。仅在 AI 或其他应用让 NoaTTS 朗读时生效（与 HTTP API 的 `/gap` 等是同一组值） |
| フォルダを開く（打开文件夹） | 声卡（`voices`）・导出的音频（`output`）・剧本数据（`script_data`） |
| マスコット (ノア) | 是否显示诺亚 |
| モデル管理（模型管理） | 朗读模型的列表・下载・切换 |

使用的声音、语速、自动朗读、声音整理位于托盘的「⚙️ 読み上げ設定」（朗读设置）。

> 卸载后的模型会在下次朗读或生成时自动重新加载（仅那一次需要等待 10 秒左右，因电脑而异）。托盘的「💤 モデル退避」会停止整个朗读程序，想把 VRAM 全部腾出时请使用它；从「設定」标签页卸载时，CUDA 的基础占用（数百 MB）会保留。

## 声卡（Voice Card）

在 `voices/<名称>/` 下放置每个声音的 `config.json`（类型・声音描述・seed・参考音频・语速等）与参考音频。可从 Web UI（`run.bat`）创建与编辑。

> ⚠️ **关于随附声音**: 本仓库随附的声音有 `noa`、`man`、`man_soft`、`preset_cool`、`preset_soft`（均为自制）。若你要追加并再分发你克隆制作的（参考音频使用了第三方录音的）声音，请各自确认权利关系。

### 删除声音与回收站 🗑

删除声音后**不会立即彻底删除**。它会被移到 `voices_trash/` 文件夹（项目根目录）并**保留 30 天**，之后自动彻底删除。30 天内可以恢复。

- **入口**：在托盘中打开「⚙️ 读出设置」（読み上げ設定），展开「**声音整理**」（ボイスの整理）。用列表（带筛选）中的 🗑 删除，在「回收站」标签页用「↩ 恢复」还原。Voice Studio 的「删除此声音」按钮也会进入同一个回收站。
- **无法删除的声音**：随附声音（`noa`、`man`、`man_soft`、`preset_cool`、`preset_soft`）以及**当前正在用于读出的声音**。它们会以灰色显示并注明原因。
- **恢复时**：若已存在同名声音，则以「`名称_復元`」（恢复）的名称还原。
- **彻底删除的时机**：超过 30 天的项目会在托盘启动时以及删除声音时自动删除。
- ⚠️ `voices_trash/` 位于项目文件夹内。重新安装文件夹或执行 `git clean` 也会清除回收站中的内容。

---

## 文件夹结构（面向开发者）

代码按功能分类到各个包中。入口点与设置路径基准（`config.py`）仍保留在根目录下。

```
engine/   TTS 合成核心（irodori_v5_engine, remote_v5_engine, engine_control, audio_utils, models_catalog, emotion_emoji, text_utils, style_palette＝语气按钮, voice_check＝音质判断, say_error＝错误提示, ai_prompt＝粘贴给 AI 的文字）
voice/    声音管理（voice_manager, voice_creation, random_desc, voice_trash＝回收站）
ui/       Voice Studio 的 UI 部件（ui_voice_create/, settings_tab＝设置页, look＝外观, mascot・noa_lines＝诺亚）
daemon/   读出守护进程
script_page/ 剧本页面（server, synth, listen＝听写检查, web/）
conf/     设置・读音词典（settings.json※ / settings.default.json / reading_dict.json）
tests/    测试
logs/     运行日志（daemon.log＝朗读 daemon 的输出。不受 git 管理）
assets/ docs/ voices/   素材・数据
```

根目录下的 `.py` 是入口点（`app.py` / `tray.py` / `noa_tts_daemon.py` / `noa_launcher.py` / `tts_api_window.py` / `webview_window.py` / `download_models.py`）、安装辅助（`install_deps.py` / `detect_cuda.py` / `verify_portable.py`），以及全局引用的基础设施（`config.py`）。`bat`・`NoaTTS.exe` 按文件名启动这些文件，因此未移动。

> ※ `conf/settings.json` 会在首次启动时从 `conf/settings.default.json` 复制生成，此后随用户设置被改写，因此不纳入 git 管理。

---

## 更新历史

变更点请参阅 [CHANGELOG.md](CHANGELOG.md)。最新版为 **v2.0.3**。近期变更汇总在[最近更新](#whats-new)。

---

## 许可证

本应用的代码以 [MIT License](LICENSE) 分发。
所使用的 TTS 模型及随附声音的许可证，遵循各提供方的条款。

- **Irodori-TTS** — 代码与模型均为 **MIT 许可证**，**可商用**（[代码](https://github.com/Aratako/Irodori-TTS) / 模型卡: [Irodori-TTS-v5-Small](https://huggingface.co/Aratako/Irodori-TTS-v5-Small)・[Irodori-TTS-v5-Small-MF](https://huggingface.co/Aratako/Irodori-TTS-v5-Small-MF)）。
  但**禁止未经本人同意克隆现实人物（声优・名人等）的声音，以及制作深度伪造（deepfake）或虚假信息**。

> ⚠️ 最终能否使用（含商用），请**根据所使用的模型、所参考的克隆源音频、各依赖组件的许可证，自行确认后判断**。本项目对这些使用结果不承担责任。
