"""torch (CUDA 版) と依存ライブラリを入れる。first_run_setup.bat / setup.bat から呼ばれる。

使い方: python install_deps.py <CUDA タグ (cu128 / cu126)>
  1. torch / torchaudio 2.10 系を PyTorch の CUDA 置き場から入れる
  2. torchcodec 0.10 系を PyPI から入れる (Windows 版は PyPI にしか無い)
  3. 入った torch 一式の版に固定して requirements.txt を入れる。irodori-tts は torch>=2.10 としか
     書いていないので、固定しないと PyPI の新しい CPU 版で上書きされて GPU で動かなくなる。
終了コード: 0 = 成功。失敗した段で止まり、その pip の終了コードを返す。
"""
import importlib.metadata as md
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
TORCH_FAMILY = ("torch", "torchaudio", "torchcodec")


def pip(*args) -> int:
    print(f"[install_deps] pip install {' '.join(args)}", flush=True)
    return subprocess.run([sys.executable, "-m", "pip", "install", *args], cwd=ROOT).returncode


def main() -> int:
    tag = sys.argv[1] if len(sys.argv) > 1 else "cu128"
    index = f"https://download.pytorch.org/whl/{tag}"
    rc = pip("torch>=2.10,<2.11", "torchaudio>=2.10,<2.11", "--index-url", index)
    if rc:
        return rc
    rc = pip("torchcodec>=0.10,<0.11")
    if rc:
        return rc
    pins = []
    for name in TORCH_FAMILY:
        pins.append(f"{name}=={md.version(name)}")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("\n".join(pins) + "\n")
        constraints = f.name
    try:
        print(f"[install_deps] constraints: {pins}", flush=True)
        return pip("-r", os.path.join(ROOT, "requirements.txt"), "-c", constraints, "--extra-index-url", index)
    finally:
        try:
            os.remove(constraints)
        except OSError:
            pass


if __name__ == "__main__":
    sys.exit(main())
