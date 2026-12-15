@echo off
rem Claude Duet からの通知を受けて NoaTTS で読み上げる、Remote Control の待ち受けを起動する。
rem 前提: NoaTTS の daemon が起動していること / プラグイン noa-tts@noatts を入れてあること
rem       このフォルダで一度 claude を起動して「信頼する」を選んであること (README 参照)。
rem 権限は settings.json で「say だけ許可・ほかは拒否」に絞る。dontAsk は許可リストに無い道具を黙って拒否する。
cd /d "%~dp0"
claude remote-control --name noa-tts --spawn same-dir --permission-mode dontAsk --settings "%~dp0settings.json"
if errorlevel 1 pause
