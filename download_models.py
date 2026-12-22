"""読み上げモデル (Irodori-TTS v5 MF) を事前ダウンロードする (setup.bat / first_run_setup.bat から呼ばれる)。

GPU ロードはせず、HuggingFace から重みファイルをローカルキャッシュへ落とすだけ。
これを setup 時に実行しておくと、アプリ初回起動時の「モデルDL待ち」が無くなる。

ボイスデザイン用の元モデル (Aratako/Irodori-TTS-v5-Small) は「使う時に自動DL」されるため、
ここでは落とさない (約4.5GB の節約)。
"""
import sys


def _dl_v5():
    from config import AppConfig
    from engine.irodori_v5_engine import IrodoriV5Engine
    from irodori_tts.inference_runtime import InferenceRuntime, RuntimeKey, download_hf_checkpoint

    repo = AppConfig.load().irodori_v5_checkpoint or IrodoriV5Engine.DEFAULT_CHECKPOINT
    print(f"[download] 読み上げモデル: {repo}", flush=True)
    # tokenizer が checkpoint と同じ repo に同梱されているので専用の関数で取る
    checkpoint = download_hf_checkpoint(repo)
    # codec など起動に要る残りのファイルは、CPU で一度ロードして取る (推論はしない)
    print("[download] CPU でロードして codec などの依存ファイルを取得します...", flush=True)
    InferenceRuntime.from_key(
        RuntimeKey(
            checkpoint=checkpoint,
            model_device="cpu",
            codec_device="cpu",
            model_precision="fp32",
            codec_precision="fp32",
        )
    )
    print("[download] 依存ファイル一式の取得完了", flush=True)


def main():
    print("=== モデル事前ダウンロード (Irodori-TTS v5) ===", flush=True)
    try:
        _dl_v5()
    except Exception as e:
        print(f"[download] 失敗: {e}", flush=True)
        print("  ※ ネットワーク接続を確認してください。アプリ初回起動時に再取得を試みます。", flush=True)
        return 1
    print("=== ダウンロード完了 ===", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
