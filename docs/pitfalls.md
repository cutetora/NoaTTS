# 落とし穴メモ（後から直すと作り直しになる箇所）

## ボイスの削除とゴミ箱（`voice/voice_trash.py`）

- **フォルダ名の形式 `名前__YYYYmmdd-HHMMSS` は固定。** 30日の起算はこの日時で数える（mtime は復元やコピーで変わる）。
  形式を変えると、古い項目は「解釈できないので触らない」扱いになり、自動では消えなくなる（安全側だが残り続ける）。
- **ゴミ箱は `voices/` の外（`voices_trash/`）。** 中に置くと `GET /voices`・各 UI の一覧・`list_voices` に出てしまう。
  プロジェクトの中なので、フォルダの入れ直しや `git clean -fdx` で消える（README に明記）。`.gitignore` に入れてある。
- **ボイス一覧とカードの読み書きはフォルダ名ではなく `config.json` の `name` を使う**（`VoiceManager.list_voices` / `save_voice`）。
  復元で「名前_復元」に改名する時は、`config.json`（と `config.default.json`）の `name` も書き換える。
  そうしないと一覧に同名が2つ並び、どちらも元のカードを開く。
- **「読み上げ中」の判定は、判定できなければ拒否にする。** daemon のポートが開いているのに `/health` が読めない時
  （合成中で応答が遅い等）に「使っていない」と扱うと、使用中のボイスを消してしまう。`_active_voice.txt` との和集合で見る。
  `/say_wav`・`/v1`・掛け合い（`voice` 指定）が一時ロードして使っている別ボイスは `voice_name` を変えないので、
  `/health` の `voice` には出ない。そのため worker が使用中の声を `busy_voices` として `/health` に出し、整理側はそれも拒否の対象にする。
  `_active_voice.txt` は「ファイルが無い」時だけ無視し、読めない理由が別なら拒否する。
- **削除の対象はフォルダ名の完全一致で探す。** 名前の前後の空白は削らず拒否する（`strip` すると `" 花子"` が `"花子"` を指す）。
  大文字小文字の無視は、読み上げ中の照合と、復元時の同名チェックだけに使う。移動元がリンクのものは入れない（戻せず消えもしなくなるため）。
- **同梱判定は「名前が `BUNDLED_VOICES`（noa / man / preset_cool / preset_soft）」または「`config.default.json` を持つ」の和集合。** 後者はフォルダごと複製したものも消せなくなる（消せない側に倒している）。
- **削除は daemon の HTTP を使わず、設定ウィンドウ（pywebview の Python 側）が直接ファイルを動かす。**
  daemon の HTTP は `Access-Control-Allow-Origin: *` なので、削除用のエンドポイントを足すと外部ページから叩かれる。
  js_api の引数は名前/項目名の文字列だけ。`voice_trash` 側で形式・親ディレクトリ・リンクを検証する。
- **シンボリックリンク／ジャンクションは辿らない。** 完全削除（`rmtree`）と復元で、リンク先の外のフォルダに及ばせない。
- **移動は `os.replace`。** 同じドライブ内の移動なので一瞬だが、Windows ではファイルを開いている間は失敗する（`PermissionError`）。
  失敗したら「使用中の可能性」を返して何も動かさない。これに頼って「使用中」の判定を省かない（Irodori の `.pt` は開きっぱなしにならない）。
- **Voice Studio（Gradio）は別プロセス。** 設定ウィンドウで消しても、Gradio のドロップダウンは再読み込みするまで古い一覧が残る。
  古い一覧のまま操作しても、`load_voice` が失敗するだけで復活はしない（`save_voice_action` は意図的に新規作成する関数）。
- **トレイ起動時の掃除は握りつぶす（失敗しても起動を止めない）。** 掃除はほかに、削除時と整理カードを開いた時にも走る。

## 読み上げ API のオプション（`daemon/api_options.py`）

- `volume` は「以降の読み上げにも続く」仕様（`voice`/`speed`/`caption`/`cache` は「その回だけ」）。README に明記済み。
- `caption` は 省略/`null`=ボイス既定、`""`=感情なし。`cache` の `null` は「指定なし」。クライアントの意味が変わるので、変更時は README の「変わる点」に書く。
- 音声キャッシュのキー（`TTSWorker._cache_path`）は変えない。変えると既存のキャッシュがすべて使われないまま残る。

## インストーラーの更新（`installer.iss` / `installer/stop_app.ps1`）

- **更新で上書きされる＝配布物に入っているファイル。** `ignoreversion` で全部上書きする。利用者が書き換えるファイルを配布物に入れない
  （ボイスの `config.json`、`conf/settings.json`、`gap.txt` 等は実行時に作られるので安全）。配布物に入っていて利用者が追記する
  `conf/reading_dict.json` だけは `onlyifdoesntexist` にしてある（代償: 将来の版で既定の辞書が増えても既存の利用者には届かない）。
- **更新前にアプリを止める。** Inno 標準の「使用中のアプリを閉じる」はウィンドウの無い `pythonw` を閉じられず、無人実行
  （`/VERYSILENT`）では中断してロールバックする。`PrepareToInstall` で `stop_app.ps1` を呼ぶ。止める対象はインストール先配下の
  プロセスだけで、別の場所（開発フォルダなど）の daemon には `/quit` を送らない。
- **`requirements.txt` が変わった更新では、`installer/update_deps.py` が `pip install -r` を走らせる。** `site-packages	orch` がある環境だけ。
  torch が無い環境で入れると CPU 版の torch が入って動かなくなる。さらに torch / torchaudio / torchvision は「今入っている版」に
  固定して（`-c`）実行するので、要求が食い違うと置き換わらずに pip が失敗して止まる（CUDA 版は守られる）。
  最後に入れ終えた `requirements.txt` のハッシュを `python\.req_sha256` に持ち、成功したときだけ書き換える（失敗した更新は、
  インストーラーを再実行すると再試行される）。印が無い環境は、上書き前の `requirements.txt` のハッシュを印にする。
  失敗しても `/VERYSILENT` の終了コードは 0 のまま（ログと、画面付きの場合のメッセージで知らせる）。
  `NoaTTS.exe`（PyInstaller 製）は依存の変化を見ないので、ZIP を上書き展開して更新する人には効かない。
- **`stop_app.ps1` はプロセスツリーごと止めない。** インストール先配下の実行ファイルだけを `Stop-Process` する（アプリが開いた
  ブラウザなど、利用者のプログラムを巻き込まないため）。インストール先が浅い場所（`D:\` など）や、`python\python.exe` と
  `NoaTTS.exe` が無いフォルダのときは何も止めない。
- ローカルで `build_portable.bat` を回すと、手元の `voices\` が丸ごと配布物に入る（CI は Git 管理分の同梱ボイスだけ）。同梱の声を足す時は `.gitignore`・`BUNDLED_VOICES`・README 3 言語をそろえる。
  その配布物でインストーラーを作ると、開発用のボイスや `config.json` が入る。リリースは CI のビルドで行う。
- アンインストールは `python\` 配下（初回セットアップで入った torch 等）を消さない。Inno は自分が入れたファイルしか消さないため。
- `.iss` は日本語を含むので UTF-8 の BOM が要る（無いと文字化けする）。

## Irodori v5（v2.0.0 から v5 だけ。`engine/irodori_v5_engine.py`）

- **Qwen3-TTS・Irodori v3 とは同じ環境に入らないので外した。** v5 は Python 3.12 以上と `transformers>=5.12.1,<6` が要る。
  Qwen3-TTS は `transformers==4.57.3` に固定、v3 は `transformers<5`、パッケージ名も v3/v5 とも `irodori_tts`。
  Qwen3 の transformers 5 対応フォーク（qwen-tts-compat）も試したが、読み込みに失敗するか文末で止まらず使えなかった（2026-12）。
- **torch は 2.10 系の CUDA 版に固定して依存を入れる（`install_deps.py`）。** `irodori-tts` は `torch>=2.10` としか書いておらず、
  固定しないと PyPI の CPU 版で上書きされる。`torchcodec` の Windows 版は PyPI にしか無い（PyTorch の cu128 置き場は Linux 版だけ）。
  更新インストール（`installer/update_deps.py`）も torch 一式（torchcodec を含む）を固定する。
- **torchcodec は FFmpeg の共有 DLL が無いと読み込めない（配布先には普通無い）。** `irodori_tts.audio_io` は失敗すると soundfile に落ちるので
  wav / flac / ogg / mp3 は読めるが、m4a などは読めない。参照音声は wav を勧める。
- **cu128 版の torch は Compute Capability 7.5 未満（GTX 10 系など）を外している。** `detect_cuda.py` は古い GPU とドライバ 12.6〜12.7 に cu126 を選ぶ。
  RTX 50 系は cu128 が必須。ドライバが CUDA 12.6 未満なら `old` を返し、セットアップは警告して続ける。
- **同梱 Python を 3.11 → 3.12 に上げたので、古い `python\` に上書きすると 3.11 の site-packages が混ざって起動できない。**
  インストーラーは `python\python311.dll` があれば `python\` を丸ごと消す（`[InstallDelete]` の `IsOldPython`）。ZIP 版は新しいフォルダに展開してもらう。
  次に Python の版を上げる時も、判定の DLL 名を足すこと。
- **`NoaTTS.exe`（PyInstaller 製）はリポジトリに入っているバイナリ。`noa_launcher.py` を変えたら exe も作り直してコミットする。**
  作り直し忘れで、v2.0.0 の直後は開発フォルダの exe が `pyw -3.11` でトレイを立て、daemon が無言で落ちていた（2026-12-22 に作り直し）。
  作り方: `uvx --python 3.12 --from pyinstaller pyinstaller --onefile --noconsole --icon <絶対パス>\assets\noa.ico --name NoaTTS noa_launcher.py`
  （`--specpath` を変えると `--icon` の相対パスはそこ基準になるので絶対パスで渡す）。
- **トレイは daemon の出力を `logs\daemon.log` に残し、待ち受け前に落ちたらトースト通知を出す。** 以前は出力を捨てていて、起動失敗に気づけなかった。
- **試験用に別ポートで立てる時は環境変数を使う。** `NOATTS_HTTP_PORT` / `NOATTS_PIPE_NAME`（`\\.\pipe\` から書く。名前だけだと pipe 作成に失敗して daemon が終了する）/
  `NOATTS_PID_FILE`。どれかを忘れると本番の daemon とぶつかる。
- **v5 に感情の絵文字をそのまま渡さない。** 制御には使われず、音声が伸びる（中央値 +0.8 秒、最大 +2 秒）。v5 の engine は絵文字を外して
  `EMOJI_STYLE_V5` の日本語を Style caption にする。絵文字を足したら `EMOJI_STYLE_V5` にも足す（`tests/test_v5_emoji.py` が検出する）。
- **既定の MeanFlow 版は Voice caption（声の説明文）を受け付けない。** デザイン声のカードは `sample.wav` を参照音声にして読む。サンプルが無いデザイン声は読めない。
- **v1 のカードの prompt キャッシュ（v3 の `clone_prompt.pt`・Qwen3 の `clone_prompt.pkl`）は読まない。** `.pkl` は Qwen3 のクラスが無いと
  unpickle で落ち、ボイスごと読めなくなる（daemon の `_load_voice_card`・一括生成・調整パネル）。
- **v1 のカードの `clone_prompt.pt`（v3 の latent）は v5 で使わない。** v5 のランタイムが参照音声のエンコード結果をファイル（パス・更新時刻・サイズ）ごとにメモリに持つ。
- **音声キャッシュのキーに engine の `cache_tag` を足している。** 外すと v1（v3）で作った WAV を v5 で再生する。
- **Voice Studio の生成は daemon の `POST /synth` 経由（`engine/remote_v5_engine.py`）。** モデルを 1 つにして VRAM を増やさないため。
  daemon が止まっている時はエラーにする。`/health` の `engine` が `v5` でない（古い版の daemon が残っている）時も断る。
- **`/synth` は参照音声のパスを読むので、`Origin` ヘッダ付き（＝ブラウザ）の要求を断っている。** 他のエンドポイントは
  `Access-Control-Allow-Origin: *` なので、同じ作りにするとどの Web ページからでもローカルの音声ファイルを読ませられる。
- **v5 のボイスデザインは元モデルを別に読み込む（`TTSWorker._get_design_engine`）。** ロックは必ず `_design_lock` → `_model_lock` の順
  （逆にするとデッドロック）。外すのは `ui_idle_unload_sec` 使わなかった時。読み込み中も読み上げは止まらない。
- **スタジオでは、保存済みのデザイン声の試聴を `sample.wav` 経由にしている（`test_saved_voice`）。** 説明文から作り直すと
  daemon の読み上げ（MF＋`sample.wav`）と別の声になる。
- **daemon は名前に `-v5` を含まない repo を `/model` で断る。** 古い設定や外部から v3 の repo が来ると、読ませた時点で落ちて読み上げが止まるため。
  使用モデルは `irodori_v5_checkpoint` に保存する（古い `irodori_checkpoint` などは `AppConfig.load()` が読み捨てる）。
- **DeNA の PDD 蒸留版は入れていない。** 本家のクラスとサンプラーをプロセスごと差し替える方式で、本家コミット 671c62b でしか確かめられていない。
  差し替えた後に MF などを読むと形が合わず落ちる。入れるなら PDD 専用のプロセスにする。
- **透かし（SilentCipher）は本家の既定どおり付く。** 1 文あたり約 0.02 秒（RTX 5090）。外す時は生成音声に識別情報が残らなくなる点を説明に書く。
- **faster-whisper にはファイルではなく 16kHz の配列を渡す（`check_speech_content`）。** 1.2.1 のファイル読み込みは PyAV 19 で消えた引数
  （`metadata_errors`）を使うので落ちる。例外は「チェック失敗」という NG 扱いになり、全行が 3 回ずつ作り直されていた（v2.0.0〜v2.0.1）。
- **Style caption は、感情の名前だけだとほとんど効かない。声の高さ・速さ・息まで文で書く。**（2026-12-22 に 3 声 × 2 文 × 2 seed で測定。
  指示なしの seed 違いのばらつきを 1 とした変化の大きさ。聞いた印象ではなく、音量・高さ・速さ・息などの量）
  - 「怒って」0.9 →「怒りを押し殺した低い声で、ゆっくり凄むように話している。」3.5、「真剣に」0.4 →「真剣な様子で、低く落ち着いた声で一言ずつ重く話している。」3.0。
    感情列の 1 文字は 喜 0.4・哀 0.6・楽 0.3・怒 1.8。驚き・呆れ・自信は、文にしても 1 前後で弱い。
  - 2 つ重ねる時は、文を並べても、順を逆にしても、1 文にまとめても差が無かった。**例外は「囁く」と気持ち・態度の組み合わせ**で、別々の文だと囁きが消える
    （英語タグの `<whisper>` を本文に付けても同じ）。「耳元で怯えながら囁くように、息だけのひそひそ声で話している。」の 1 文にすると残る。
  - 指示の文が読み上げに混ざることは無かった（短いセリフ 4 文 × 2 声 × 3 seed × 指示 5 種 = 120 本で 0 件）。だからリトライでも指示は外さない。
  - 上限は 256 トークン（日本語で 400 字くらい）。超えると v5 は切り詰めずに例外を出す。

- **話し方のボタンの文は `script_page/web/palette.json` が元。** 台本・保存済みボイス調整・読み上げ設定の 3 か所が読む（`engine/style_palette.py`）。
  感情絵文字の文（`EMOJI_STYLE_V5`）は別に持っているので、文を直す時は両方そろえる。
- **ノアの案内（`ui/noa_lines.py`）は画面の名前と elem_id に頼っている。** ボタンやタブの名前を変えたら `tests/test_noa_guide.py` を流す。
  「台本」タブは押すと別ページへ移って案内が消えるので、`click` ではなく `point`（光らせるだけ）にする。
- **台本ページのノアは `ui/mascot.py` の同じ JS を `/script/noa.js` で配る。** 違いは `PAGE` で分ける。ノアの色や部品は台本ページの CSS
  （`button`・`color-scheme` など全体への指定）の影響も受けるので、片方を直したら両方の画面を見る。
- **ザラザラの判定（`engine/voice_check.py`）は、人の答え 12 本に合わせた仮の基準。** ザラザラ 4 本が全部引っかかり、きれいな 8 本は引っかからない。
  ただし「声と雑音の比」の基準は 1 本だけを根拠に決めた。前に「こもり・雑音」と付いた 16 本では 4 本を見逃す。印を付けるだけにして、勝手に捨てない。
  - 10kHz より上の音の量では見分けられない（少なくても「きれい」と言われた声がある。同梱の `man` も少ない）。
  - 説明文によっては、何度作り直しても直らない（「明るく元気な声の若い女性。」は 6 回中 6 回）。だから回数を増やしても効かない。
- **女の子・男の子の声の説明 (`voice/random_desc.py`) に言葉を足す時は、先にザラザラの割合を測る。** 2026-12-23 に 96 本で、「落ち着いた声」は 24 本中 9 本、「眠たげ」は 8 本中 5 本、「明るく弾んだ」は 8 本中 3 本がザラザラと判定されたので外した。
  残した言葉では 40 個中 5 個が 1 本目でザラザラ、作り直しても残ったのは 2 個。
  男の子の声は 272 本で測り、「優しい」「柔らかい」「若い男性」「おっとりゆっくりした」「気だるげな」など、4 割前後がザラザラの言葉を外した。
  **「少年」「男の子」は、男の声に聞こえるかも測る。** 声の性別を当てるモデル (audeering/wav2vec2-large-robust-6-ft-age-gender) で、「高めの声」の少年は 14 本中 13 本が男と判定されなかった。だから「男の子」は入れず、少年と「高め」はおまかせでは組ませない。「男子高校生」は 20 本中 18 本が男。
- **Voice Studio の色は `script_page/web/look.css` が元。** `ui/look.py` がそこから色の定義 2 行だけを抜き出し、`ui/look.css` が Gradio の色の名前に割り当てる。look.css の `[data-look=a]{--bg:…}` の形を変えると起動時に止まる。
  `gr.Blocks(css=)` に書くと Gradio がセレクタを書き換えるので、`launch(head=)` で入れている。作るボタン (赤 / 水色) にするのは `elem_classes="go"` を付けたものだけ。
- **画面に出すエラーは `engine/say_error.py` を通す。** 利用者にそのまま見せる文は `UserError`、それ以外は `say_error(e)` で日本語にする（元の例外はコンソールに出る）。
  Gradio の数の欄は、消すと `None` が来るので `num(v, 既定)` で受ける。ボタンを足したら `tests/test_blank_inputs.py` にも空欄の場合を足す。
- **台本の表は `batch.script_io.script_df` / `script_rows` で受ける。** そのまま `str()` にすると空欄が「nan」になり、読み上げてしまう。
  `generated_audio` などの行番号は `script_rows` の表の番号なので、別の作り方をした表と混ぜない。
- **AI に貼る文は `assets/ai_prompt.txt` が元。** README 3 つにも同じ文があり、`tests/test_noa_guide.py` がそろっているか確かめる。

## 台本ページ（`script_page/`。Voice Studio の `/script/`）

- **Gradio のルートより前に置く（`script_page.attach`）。** Gradio は `/{page}` を何でも受けるので、後ろに足すと届かない。
  `/assets` も Gradio が使っているため、画面からの参照はすべて相対パス（`./api/…`、`assets/…`）にする。
- **テイクの ID は声・参照音声の更新時刻・文・指示・seed などのハッシュ。** 計算のしかたを変えると、作り済みのテイクが使い回されなくなる
  （台本からは ID で参照しているので、聞くことはできる）。
- **`state.json` は保存のたびに `rev` を 1 増やし、古い `rev` の保存を断る。** 2 つの窓で開いた時に、古いほうが台本を丸ごと上書きするのを防ぐため。
- **`script_data/` は利用者のデータ。** 配布物に入れない（`build_portable.bat` の一覧に足さない）。テイクは自動では消えず、1 本 0.3〜0.6MB ずつ増える。
- **生成の順番待ちは画面の側（`app.js` の `jobs`）が持つ。** ページを閉じると残りは作られない（閉じる前に確認を出す）。
- **見た目（暗い / 明るい）は `localStorage` だけでなく台本のデータにも残す。** pywebview の窓は、閉じると `localStorage` が消えるため。
- 開発中の版を本番と並べて見る時は `NOATTS_UI_PORT`（Voice Studio のポート）と `NOATTS_VOICES_DIR`（ボイスの置き場）で分ける。
