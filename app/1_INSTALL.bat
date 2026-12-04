@echo off
title AK Song Generator - Install
cd /d "%~dp0"
if not exist "%~dp0requirements.txt" ( echo ZIP ke andar se mat chalao! Pehle zip par right-click karke "Extract All" karo, phir us folder mein 1_INSTALL.bat chalao. & pause & exit /b 1 )
if not exist "%~dp0app.py" ( echo app.py nahi mila. Saari files ek hi folder mein extract karo. & pause & exit /b 1 )
echo ==================================================
echo   AK SONG GENERATOR - ONE TIME INSTALL
echo   Internet chahiye (approx 8.3 GB). 20-60 minute.
echo   Disk par kam se kam 14 GB jagah honi chahiye.
echo ==================================================
echo [1/7] Microsoft Visual C++ Runtime (Yes dabana agar pooche)...
if not exist "%SystemRoot%\System32\vcomp140.dll" (
  echo   Agar Windows "Yes/No" pooche to Yes dabao - popup taskbar mein chhupa ho sakta hai.
  curl.exe -L --fail --retry 3 -o "%TEMP%\vc_redist.x64.exe" "https://aka.ms/vs/17/release/vc_redist.x64.exe"
  "%TEMP%\vc_redist.x64.exe" /install /quiet /norestart
)
if not exist "tools\uv.exe" (
  echo [2/7] Setup tool download...
  mkdir tools 2>nul
  curl.exe -L --fail --retry 3 -o "tools\uv.zip" "https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip"
  powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -Force 'tools\uv.zip' 'tools'; Remove-Item 'tools\uv.zip'"
)
if not exist "tools\uv.exe" ( echo Download fail. Internet check karo. & pause & exit /b 1 )
set UV_CACHE_DIR=%~dp0tools\cache
set UV_PYTHON_INSTALL_DIR=%~dp0tools\python
echo [3/7] Python 3.11 + app...
if not exist ".venv\Scripts\python.exe" (
  tools\uv.exe venv --python 3.11 .venv
  if errorlevel 1 ( echo Python setup fail. & pause & exit /b 1 )
)
tools\uv.exe pip install --python .venv\Scripts\python.exe -r requirements.txt
if errorlevel 1 ( echo Install fail. App dobara kholo. & pause & exit /b 1 )
echo [4/7] AI music models (6.5 GB, sabse lamba step)...
mkdir models 2>nul
if not exist "models\Qwen3-Embedding-0.6B-Q8_0.gguf" (
  echo   Download: Qwen3-Embedding-0.6B-Q8_0.gguf
  curl.exe -L --fail --retry 5 -C - -o "models\Qwen3-Embedding-0.6B-Q8_0.gguf.part" "https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/main/Qwen3-Embedding-0.6B-Q8_0.gguf" && move /y "models\Qwen3-Embedding-0.6B-Q8_0.gguf.part" "models\Qwen3-Embedding-0.6B-Q8_0.gguf" >nul
)
if not exist "models\Qwen3-Embedding-0.6B-Q8_0.gguf" ( echo Download fail: Qwen3-Embedding-0.6B-Q8_0.gguf. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
if not exist "models\acestep-5Hz-lm-0.6B-Q8_0.gguf" (
  echo   Download: acestep-5Hz-lm-0.6B-Q8_0.gguf
  curl.exe -L --fail --retry 5 -C - -o "models\acestep-5Hz-lm-0.6B-Q8_0.gguf.part" "https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/main/acestep-5Hz-lm-0.6B-Q8_0.gguf" && move /y "models\acestep-5Hz-lm-0.6B-Q8_0.gguf.part" "models\acestep-5Hz-lm-0.6B-Q8_0.gguf" >nul
)
if not exist "models\acestep-5Hz-lm-0.6B-Q8_0.gguf" ( echo Download fail: acestep-5Hz-lm-0.6B-Q8_0.gguf. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
if not exist "models\acestep-5Hz-lm-1.7B-Q8_0.gguf" (
  echo   Download: acestep-5Hz-lm-1.7B-Q8_0.gguf
  curl.exe -L --fail --retry 5 -C - -o "models\acestep-5Hz-lm-1.7B-Q8_0.gguf.part" "https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/main/acestep-5Hz-lm-1.7B-Q8_0.gguf" && move /y "models\acestep-5Hz-lm-1.7B-Q8_0.gguf.part" "models\acestep-5Hz-lm-1.7B-Q8_0.gguf" >nul
)
if not exist "models\acestep-5Hz-lm-1.7B-Q8_0.gguf" ( echo Download fail: acestep-5Hz-lm-1.7B-Q8_0.gguf. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
if not exist "models\acestep-v15-turbo-Q8_0.gguf" (
  echo   Download: acestep-v15-turbo-Q8_0.gguf
  curl.exe -L --fail --retry 5 -C - -o "models\acestep-v15-turbo-Q8_0.gguf.part" "https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/main/acestep-v15-turbo-Q8_0.gguf" && move /y "models\acestep-v15-turbo-Q8_0.gguf.part" "models\acestep-v15-turbo-Q8_0.gguf" >nul
)
if not exist "models\acestep-v15-turbo-Q8_0.gguf" ( echo Download fail: acestep-v15-turbo-Q8_0.gguf. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
if not exist "models\vae-BF16.gguf" (
  echo   Download: vae-BF16.gguf
  curl.exe -L --fail --retry 5 -C - -o "models\vae-BF16.gguf.part" "https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/main/vae-BF16.gguf" && move /y "models\vae-BF16.gguf.part" "models\vae-BF16.gguf" >nul
)
if not exist "models\vae-BF16.gguf" ( echo Download fail: vae-BF16.gguf. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
echo   Desi Style LoRA (RagaLoRA, 44 MB, Apache-2.0)...
mkdir "adapters\RagaLoRA" 2>nul
for %%F in (adapter_config.json adapter_model.safetensors) do (
  if not exist "adapters\RagaLoRA\%%F" (
    curl.exe -L --fail --retry 5 -C - -o "adapters\RagaLoRA\%%F.part" "https://huggingface.co/veeceey/RagaLoRA-indian-music-ace-step/resolve/main/%%F" && move /y "adapters\RagaLoRA\%%F.part" "adapters\RagaLoRA\%%F" >nul
  )
)
if not exist "adapters\RagaLoRA\adapter_model.safetensors" echo   (Desi Style download nahi hua - app bina iske chalega)
echo [5/7] Word Check model (Whisper small, 480 MB)...
mkdir "models\whisper-small" 2>nul
if not exist "models\whisper-small\config.json" (
  echo   Download: whisper-small\config.json
  curl.exe -L --fail --retry 5 -C - -o "models\whisper-small\config.json.part" "https://huggingface.co/Systran/faster-whisper-small/resolve/main/config.json" && move /y "models\whisper-small\config.json.part" "models\whisper-small\config.json" >nul
)
if not exist "models\whisper-small\config.json" ( echo Download fail: whisper-small\config.json. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
if not exist "models\whisper-small\tokenizer.json" (
  echo   Download: whisper-small\tokenizer.json
  curl.exe -L --fail --retry 5 -C - -o "models\whisper-small\tokenizer.json.part" "https://huggingface.co/Systran/faster-whisper-small/resolve/main/tokenizer.json" && move /y "models\whisper-small\tokenizer.json.part" "models\whisper-small\tokenizer.json" >nul
)
if not exist "models\whisper-small\tokenizer.json" ( echo Download fail: whisper-small\tokenizer.json. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
if not exist "models\whisper-small\vocabulary.txt" (
  echo   Download: whisper-small\vocabulary.txt
  curl.exe -L --fail --retry 5 -C - -o "models\whisper-small\vocabulary.txt.part" "https://huggingface.co/Systran/faster-whisper-small/resolve/main/vocabulary.txt" && move /y "models\whisper-small\vocabulary.txt.part" "models\whisper-small\vocabulary.txt" >nul
)
if not exist "models\whisper-small\vocabulary.txt" ( echo Download fail: whisper-small\vocabulary.txt. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
if not exist "models\whisper-small\model.bin" (
  echo   Download: whisper-small\model.bin
  curl.exe -L --fail --retry 5 -C - -o "models\whisper-small\model.bin.part" "https://huggingface.co/Systran/faster-whisper-small/resolve/main/model.bin" && move /y "models\whisper-small\model.bin.part" "models\whisper-small\model.bin" >nul
)
if not exist "models\whisper-small\model.bin" ( echo Download fail: whisper-small\model.bin. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
echo [6/7] Inspire tagger model (CLAP audio, 78 MB)...
mkdir "models\clap" 2>nul
if not exist "models\clap\audio_model_quantized.onnx" (
  echo   Download: clap\audio_model_quantized.onnx
  curl.exe -L --fail --retry 5 -C - -o "models\clap\audio_model_quantized.onnx.part" "https://huggingface.co/Xenova/larger_clap_music_and_speech/resolve/main/onnx/audio_model_quantized.onnx" && move /y "models\clap\audio_model_quantized.onnx.part" "models\clap\audio_model_quantized.onnx" >nul
)
if not exist "models\clap\audio_model_quantized.onnx" ( echo Download fail: clap\audio_model_quantized.onnx. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
echo   Stems AI (Demucs, MIT, approx 900 MB) - ye fail ho to bhi app chalega...
if not exist "models\READY_stems.txt" (
  tools\uv.exe pip install --python .venv\Scripts\python.exe torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cpu
  tools\uv.exe pip install --python .venv\Scripts\python.exe demucs==4.0.1 soundfile
  set TORCH_HOME=%~dp0models\torch
  .venv\Scripts\python.exe -c "from demucs.pretrained import get_model; get_model('htdemucs_6s')" && echo ok> "models\READY_stems.txt"
)
if not exist "models\READY_stems.txt" echo   Stems install nahi hua - Stems tab band rahega. Baad mein 1_INSTALL.bat dobara chalao.
echo   Voice Clone AI (Seed-VC, GPL-3.0, approx 2.5 GB, alag venv) - ye fail ho to bhi app chalega...
if not exist "models\READY_voiceclone.txt" (
  if not exist "seedvc\inference.py" (
    curl.exe -L --fail --retry 5 -o "tools\seedvc.zip" "https://github.com/Plachtaa/seed-vc/archive/refs/heads/main.zip"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -Force 'tools\seedvc.zip' 'tools\seedvc_tmp'"
    if exist "seedvc" rmdir /s /q "seedvc"
    move /y "tools\seedvc_tmp\seed-vc-main" "seedvc" >nul
    rmdir /s /q "tools\seedvc_tmp" & del /q "tools\seedvc.zip"
  )
  if not exist ".venv_vc\Scripts\python.exe" tools\uv.exe venv --python 3.10 .venv_vc
  tools\uv.exe pip install --python .venv_vc\Scripts\python.exe torch==2.4.0 torchaudio==2.4.0 --index-url https://download.pytorch.org/whl/cpu
  tools\uv.exe pip install --python .venv_vc\Scripts\python.exe scipy==1.13.1 librosa==0.10.2 "huggingface-hub>=0.28.1" munch==4.0.0 einops==0.8.0 descript-audio-codec==1.0.0 transformers==4.46.3 soundfile==0.12.1 numpy==1.26.4 hydra-core==1.3.2 pyyaml pydub==0.25.1
  set HF_HUB_CACHE=%~dp0models\seedvc_hf
  set HF_HOME=%~dp0models\seedvc_hf
  pushd seedvc
  ..\.venv_vc\Scripts\python.exe inference.py --output "%~dp0models\seedvc_warm" --diffusion-steps 2 --f0-condition True --fp16 False && echo ok> "%~dp0models\READY_voiceclone.txt"
  popd
)
if not exist "models\READY_voiceclone.txt" echo   Voice Clone install nahi hua - Voice Clone tab band rahega. Baad mein 1_INSTALL.bat dobara chalao.
echo [7/7] Voice Over AI awaazein (Hindi / English / Urdu, approx 155 MB)...
.venv\Scripts\python.exe voiceover.py --download-all
if errorlevel 1 ( echo Voice Over download fail. Internet check karke App dobara kholo - jitna download hua wahan se aage chalega. & pause & exit /b 1 )
echo ok> "models\READY_v3.txt"
echo ok> "models\READY_v4.txt"
echo ok> "models\READY_v5.txt"
echo.
call "%~dp03_SHORTCUT.bat" auto
if not exist "engine\ace-server.exe" echo   DHYAN DO: engine\ace-server.exe nahi mila - gaana banane ke liye purane AK Music Studio ke engine folder ki files yahan copy karo.
echo INSTALL COMPLETE! App khul raha hai... Iske baad internet ki zarurat nahi.
if /i not "%~1"=="auto" pause
exit /b 0
