# 開発用の Python 環境 (.venv、Python 3.12) を作る。配布版は first_run_setup.bat が同じ手順で入れる。
# 使い方: pwsh scripts/setup_dev_env.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$venv = Join-Path $root ".venv"
$py = Join-Path $venv "Scripts\python.exe"

if (-not (Test-Path $py)) {
    uv venv $venv --python 3.12
}
# torch は CUDA 12.8 版。irodori-tts の cu128 extra と同じ範囲 (2.10 系) に合わせる。
uv pip install --python $py "torch>=2.10,<2.11" "torchaudio>=2.10,<2.11" `
    --index-url https://download.pytorch.org/whl/cu128
if ($LASTEXITCODE -ne 0) { throw "torch の導入に失敗" }
# torchcodec の Windows 版は PyPI にしか無い (PyTorch の cu128 置き場は Linux 版だけ)
uv pip install --python $py "torchcodec>=0.10,<0.11"
if ($LASTEXITCODE -ne 0) { throw "torchcodec の導入に失敗" }
# irodori-tts は torch>=2.10 としか書いていないので、そのままだと PyPI の新しい CPU 版で上書きされる。
# いま入った CUDA 版に固定して入れる。
$cons = Join-Path $venv "torch-constraints.txt"
& $py -c "import importlib.metadata as m; print('\n'.join(f'{p}=={m.version(p)}' for p in ['torch','torchaudio','torchcodec']))" |
    Set-Content -Encoding utf8 $cons
uv pip install --python $py -r (Join-Path $root "requirements.txt") -c $cons `
    --extra-index-url https://download.pytorch.org/whl/cu128 --index-strategy unsafe-best-match
if ($LASTEXITCODE -ne 0) { throw "依存の導入に失敗" }
& $py -c "import torch, irodori_tts, gradio; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), 'gradio', gradio.__version__)"
