"""nvidia-smi から、入れるべき PyTorch の CUDA インデックスタグ (cu128 / cu126 / old / none) を 1行で出力する。

first_run_setup.bat と setup.bat が torch の入れ先を選ぶために使う。依存は標準ライブラリのみ (torch 導入前でも動く)。
  - none : NVIDIA GPU / ドライバが見つからない
  - old  : ドライバが古く、CUDA 12.6 に対応していない (torch 2.10 が動かない)
NoaTTS は torch 2.10 系に固定しており、2.10 の CUDA 版は cu126 / cu128 / cu130 しか無い。
cu128 版は Volta 以前 (Compute Capability 7.5 未満: GTX 10 系など) を外しているので、その GPU には cu126 を選ぶ。
RTX 50 系 (Blackwell) は cu128 が必須。
"""
import re
import subprocess


def _run(args) -> str:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""


def detect() -> str:
    out = _run(["nvidia-smi"])
    m = re.search(r"CUDA Version:\s*(\d+)\.(\d+)", out)
    if not m:
        return "none"
    v = int(m.group(1)) * 100 + int(m.group(2))  # 12.8 -> 1208
    if v < 1206:
        return "old"
    caps = []
    for line in _run(["nvidia-smi", "--query-gpu=compute_cap", "--format=csv,noheader"]).splitlines():
        try:
            caps.append(float(line.strip()))
        except ValueError:
            pass
    old_gpu = bool(caps) and min(caps) < 7.5
    if v >= 1208 and not old_gpu:
        return "cu128"
    return "cu126"


if __name__ == "__main__":
    print(detect())
