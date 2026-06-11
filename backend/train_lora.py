"""
Minimal LoRA training script (dry-run capable).

- Dry-run mode (--dry_run) validates data and prints summary without importing heavy ML libs.
- Actual training mode will import transformers, datasets, peft, etc. and run a small PEFT loop.

Usage (dry-run):
    python backend\train_lora.py --data backend\data\llama\sample_50.jsonl --dry_run

Usage (train):
    accelerate launch backend\train_lora.py --model_name_or_path /path/to/llama-7b --data backend\data\llama\alpaca_style.jsonl --output_dir ./runs/llama-lora

Note: This script is intentionally minimal and is meant as a template. For production training, tune batch sizes, gradient accumulation, quantization, and accelerator settings.
"""
import argparse
import json
from pathlib import Path


def load_jsonl(path):
    items = []
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(path)
    with p.open('r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except Exception:
                # skip malformed
                continue
    return items


def dry_run(data_file, n=5):
    items = load_jsonl(data_file)
    print(f'Loaded {len(items)} records from {data_file}')
    print('Sample entries:')
    for it in items[:n]:
        ins = it.get('instruction') or it.get('prompt') or it.get('text')
        out = it.get('output') or it.get('response') or it.get('answer')
        print('---')
        print('IN:', ins)
        print('OUT:', (out[:300] + '...') if out and len(out) > 300 else out)
    return len(items)


def train_mode(args):
    # Import heavy libs only when actually training
    try:
        from datasets import load_dataset
        from transformers import AutoTokenizer, AutoModelForCausalLM
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        import torch
    except Exception as e:
        print('Failed to import training libraries. Install requirements_training.txt and run in Linux/WSL or cloud VM.')
        print(e)
        return

    data_file = args.data
    print('Preparing dataset... (this is a minimal example)')
    ds = load_dataset('json', data_files=data_file, split='train')
    # map to prompt/response
    def map_fn(example):
        instruction = example.get('instruction') or example.get('prompt') or example.get('text')
        output = example.get('output') or example.get('response') or example.get('answer')
        return {'instruction': instruction, 'output': output}
    ds = ds.map(map_fn)

    print('Loading tokenizer and model...')
    tokenizer = AutoTokenizer.from_pretrained(args.model_name_or_path, use_fast=False)
    model = AutoModelForCausalLM.from_pretrained(args.model_name_or_path, torch_dtype='auto', device_map='auto')

    # Prepare model for k-bit training if needed
    # model = prepare_model_for_kbit_training(model)

    lora_config = LoraConfig(
        r=8,
        lora_alpha=16,
        target_modules=['q_proj','v_proj'] if 'Llama' in args.model_name_or_path or 'llama' in args.model_name_or_path.lower() else None,
        lora_dropout=0.05,
        bias='none'
    )
    model = get_peft_model(model, lora_config)

    print('Model ready for LoRA training (PEFT).')
    print('This script is a template: continue with DataCollator, Trainer or custom loop as needed.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True, help='path to alpaca-style jsonl')
    parser.add_argument('--dry_run', action='store_true')
    parser.add_argument('--model_name_or_path', default=None)
    parser.add_argument('--output_dir', default='./runs/llama-lora')
    args = parser.parse_args()

    if args.dry_run:
        n = dry_run(args.data, n=5)
        print('Dry-run complete. Records:', n)
        return

    if not args.model_name_or_path:
        print('Please provide --model_name_or_path when actually training (path to LLaMA weights).')
        return

    train_mode(args)


if __name__ == '__main__':
    main()
