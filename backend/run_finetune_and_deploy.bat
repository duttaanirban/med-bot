@echo off
REM Batch: fine-tune distilgpt2 (3 epochs), evaluate, merge, and restart FastAPI
REM Requires the project's .venv to be present and activated by this script via call
SET VENV=%~dp0..\.venv
CALL "%~dp0..\.venv\Scripts\activate.bat"
cd /d "%~dp0..%"

echo Starting fine-tune (distilgpt2) > "%~dp0runs\distilgpt2-lora-full\run.log" 2>&1
mkdir "%~dp0runs\distilgpt2-lora-full" 2>nul

REM Adjust these flags for VRAM/conservation
accelerate launch backend\train_lora_full.py --model_name_or_path distilgpt2 --data_file backend\data\llama\alpaca_style.jsonl --output_dir backend\runs\distilgpt2-lora-full --per_device_train_batch_size 1 --gradient_accumulation_steps 8 --num_train_epochs 3 --learning_rate 2e-4 --fp16 >> "%~dp0runs\distilgpt2-lora-full\run.log" 2>&1

echo Training finished, running evaluation... >> "%~dp0runs\distilgpt2-lora-full\run.log" 2>&1
.venv\Scripts\python.exe backend\evaluate_model.py --adapter_dir backend\runs\distilgpt2-lora-full --sample_file backend\data\llama\sample_50.jsonl --out backend\model_eval_report_distilgpt2_full.json >> "%~dp0runs\distilgpt2-lora-full\run.log" 2>&1

echo Merging adapter into merged checkpoint... >> "%~dp0runs\distilgpt2-lora-full\run.log" 2>&1
.venv\Scripts\python.exe backend\merge_adapter.py --adapter_dir backend\runs\distilgpt2-lora-full --out_dir backend\runs\distilgpt2-lora-full-merged >> "%~dp0runs\distilgpt2-lora-full\run.log" 2>&1

echo Restarting FastAPI server to serve new merged model... >> "%~dp0runs\distilgpt2-lora-full\run.log" 2>&1
REM Note: attempt to kill existing uvicorn processes (best-effort)
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8000"') do (
    taskkill /PID %%p /F >nul 2>&1
)
start "" /B .venv\Scripts\python.exe -m uvicorn backend.serve_fastapi:app --host 127.0.0.1 --port 8000 >> "%~dp0runs\distilgpt2-lora-full\uvicorn.log" 2>&1

echo All steps complete. Logs: "%~dp0runs\distilgpt2-lora-full\run.log" 
pause
