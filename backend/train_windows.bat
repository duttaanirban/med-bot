@echo off
REM Windows wrapper to run a small smoke test training (use virtualenv)
SETLOCAL
REM %~dp0 is the directory of this script (ends with \)
SET BASEDIR=%~dp0
REM Ensure virtualenv exists relative to repo root (one level up from this script)
IF NOT EXIST "%BASEDIR%.venv\Scripts\activate.bat" (
  echo Virtualenv not found. Create one with: python -m venv %BASEDIR%.venv
  exit /b 1
)
pushd "%BASEDIR%.."
call .venv\Scripts\activate.bat
REM Install requirements from backend folder
pip install -r "%BASEDIR%requirements_training_windows.txt"
echo Running accelerate config (non-interactive: defaults)
accelerate config default
echo Launching a short smoke test (1 epoch) on sample_50.jsonl
accelerate launch "%BASEDIR%train_lora_full.py" --model_name_or_path EleutherAI/gpt-neo-1.3B --data_file "%BASEDIR%data\llama\sample_50.jsonl" --output_dir "%BASEDIR%runs\gpt-neo-1.3B-lora-sample" --per_device_train_batch_size 1 --gradient_accumulation_steps 8 --num_train_epochs 1 --learning_rate 2e-4 --fp16
popd
pause
ENDLOCAL
