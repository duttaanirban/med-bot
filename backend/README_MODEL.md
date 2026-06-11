Model training, evaluation and serving

Quick overview
- Use `train_lora_full.py` to train LoRA adapters (configured for low-VRAM)
- Use `evaluate_model.py` to generate a report of sample outputs
- Use `merge_adapter.py` to merge the LoRA adapters into a single checkpoint
- Use `serve_fastapi.py` to serve the merged model via FastAPI

Recommended quick workflow (distilgpt2)
1. Fine-tune (run in your venv):
```
accelerate launch backend\train_lora_full.py --model_name_or_path distilgpt2 --data_file backend\data\llama\alpaca_style.jsonl --output_dir backend\runs\distilgpt2-lora-full --per_device_train_batch_size 1 --gradient_accumulation_steps 8 --num_train_epochs 3 --learning_rate 2e-4 --fp16
```

2. Evaluate:
```
python backend\evaluate_model.py --adapter_dir backend\runs\distilgpt2-lora-full --sample_file backend\data\llama\alpaca_style.jsonl --out backend\model_eval_report.json
```

3. Merge adapters for serving:
```
python backend\merge_adapter.py --adapter_dir backend\runs\distilgpt2-lora-full --out_dir backend\runs\distilgpt2-lora-merged
```

4. Serve via FastAPI (dev):
```
uvicorn backend.serve_fastapi:app --host 0.0.0.0 --port 8000
```

Notes
- For production serving consider using TGI or a GPU-backed container. For higher quality, use a larger base model (gpt-neo-1.3B) but use WSL or cloud for 4-bit/offload.
