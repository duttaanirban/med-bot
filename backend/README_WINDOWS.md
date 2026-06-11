Windows training guide (safe defaults)

Summary
-------
This guide helps you fine-tune a small causal model (e.g. EleutherAI/gpt-neo-1.3B) with LoRA on Windows without using bitsandbytes (4-bit). This is slower and uses more VRAM than 4-bit, but it's safer for an RTX 4050 (6GB) and requires fewer tricky installs.

Prerequisites
-------------
- Python 3.10+ and a virtualenv
- NVIDIA driver installed and CUDA-compatible PyTorch (check with `nvidia-smi`)
- Preferably use WSL2 for better compatibility (optional but recommended)

Install dependencies (Windows)
-----------------------------
Open an elevated PowerShell or CMD and run:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -U pip
pip install -r backend/requirements_training_windows.txt
```

Notes
-----
- This setup avoids `bitsandbytes` which can be brittle on Windows. If you want 4-bit training, use WSL or cloud.
- Keep `--per_device_train_batch_size 1` and use `--gradient_accumulation_steps` to simulate larger batches.
- Use `--fp16` only if your PyTorch/CUDA supports it on Windows.

Smoke test (short run)
----------------------
Run a quick smoke test on the small sample dataset to confirm everything works:

```powershell
# configure accelerate first (one-time)
accelerate config

# then launch a short run for 1 epoch using sample_50.jsonl
accelerate launch backend/train_lora_full.py \
  --model_name_or_path EleutherAI/gpt-neo-1.3B \
  --data_file backend/data/llama/sample_50.jsonl \
  --output_dir ./runs/gpt-neo-1.3B-lora-sample \
  --per_device_train_batch_size 1 \
  --gradient_accumulation_steps 8 \
  --num_train_epochs 1 \
  --learning_rate 2e-4 \
  --fp16
```

Troubleshooting
---------------
- OOM errors: reduce gradient_accumulation_steps or switch to a smaller model (gpt-neo-125M).
- bitsandbytes errors: omit --load_in_4bit and ensure `requirements_training_windows.txt` was used.

Next steps
----------
- If the smoke test succeeds, run a longer training run with more epochs and the full `alpaca_style.jsonl`.
- For better performance and 4-bit support, consider using WSL2 or a cloud GPU.
