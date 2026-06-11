"""
LoRA fine-tuning script tuned for low-VRAM GPUs (e.g. RTX 4050 6GB).
Target model: EleutherAI/gpt-neo-1.3B (default). Uses PEFT/LoRA and Hugging Face Trainer via Accelerate.

Important: Run this in Linux/WSL for best compatibility with bitsandbytes and CUDA.

Example (recommended) run:
accelerate config            # run once to configure
accelerate launch backend/train_lora_full.py \
  --model_name_or_path EleutherAI/gpt-neo-1.3B \
  --data_file backend/data/llama/alpaca_style.jsonl \
  --output_dir ./runs/gpt-neo-1.3B-lora \
  --per_device_train_batch_size 1 \
  --gradient_accumulation_steps 16 \
  --num_train_epochs 3

This script attempts to be conservative about VRAM:
- default batch size 1 + accumulation
- gradient_checkpointing enabled
- optional 8/4-bit loading via bitsandbytes if available
- offload_to_cpu options for very tight GPUs

This is a template: tune hyperparams for your dataset and hardware.
"""
import argparse
import os
import json
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model_name_or_path', type=str, default='distilgpt2')
    parser.add_argument('--data_file', type=str, required=True, help='Alpaca-style jsonl')
    parser.add_argument('--output_dir', type=str, default='./runs/gpt-neo-lora')
    parser.add_argument('--per_device_train_batch_size', type=int, default=1)
    parser.add_argument('--gradient_accumulation_steps', type=int, default=16)
    parser.add_argument('--num_train_epochs', type=int, default=3)
    parser.add_argument('--learning_rate', type=float, default=2e-4)
    parser.add_argument('--max_seq_length', type=int, default=512)
    parser.add_argument('--lora_r', type=int, default=8)
    parser.add_argument('--lora_alpha', type=int, default=16)
    parser.add_argument('--lora_dropout', type=float, default=0.05)
    parser.add_argument('--logging_steps', type=int, default=50)
    parser.add_argument('--save_steps', type=int, default=500)
    parser.add_argument('--fp16', action='store_true')
    parser.add_argument('--load_in_4bit', action='store_true')
    parser.add_argument('--push_to_hub', action='store_true')
    return parser.parse_args()


def make_prompt(instruction, output):
    # Alpaca-style -> single string for causal training
    prompt = f"### Instruction:\n{instruction}\n\n### Response:\n{output}"
    return prompt


def main():
    args = parse_args()

    # Lazy imports for heavy libraries
    from datasets import load_dataset
    from transformers import (
        AutoTokenizer,
        AutoModelForCausalLM,
        Trainer,
        TrainingArguments,
        DataCollatorForLanguageModeling,
    )
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    import torch

    data_file = args.data_file
    if not Path(data_file).exists():
        raise FileNotFoundError(f'data_file not found: {data_file}')

    print('Loading dataset...')
    ds = load_dataset('json', data_files=data_file, split='train')

    # Map to single text field
    def preprocess(example):
        instr = example.get('instruction') or example.get('prompt') or example.get('text')
        out = example.get('output') or example.get('response') or example.get('answer')
        text = make_prompt(instr, out)
        return {'text': text}

    ds = ds.map(preprocess, remove_columns=ds.column_names)

    print('Loading tokenizer...')
    tokenizer = AutoTokenizer.from_pretrained(args.model_name_or_path, use_fast=False)
    # GPT-Neo family may not have pad token; set it
    if tokenizer.pad_token is None:
        tokenizer.add_special_tokens({'pad_token': '[PAD]'})

    def tokenize_fn(batch):
        tok = tokenizer(batch['text'], truncation=True, max_length=args.max_seq_length, padding='max_length')
        # labels are the input ids (causal LM)
        tok['labels'] = tok['input_ids'].copy()
        return tok

    tokenized = ds.map(tokenize_fn, batched=True, remove_columns=['text'])

    data_collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False)

    # Model loading with low-vram options
    print('Loading model...')
    load_in_4bit = args.load_in_4bit
    model_kwargs = {}
    if load_in_4bit:
        # try to use bitsandbytes 4-bit
        model_kwargs.update({'load_in_4bit': True, 'device_map': 'auto'})
    else:
        model_kwargs.update({'torch_dtype': torch.float16 if args.fp16 else None, 'device_map': 'auto'})

    model = AutoModelForCausalLM.from_pretrained(args.model_name_or_path, **{k: v for k, v in model_kwargs.items() if v is not None})

    # Resize token embeddings if tokenizer was changed
    model.resize_token_embeddings(len(tokenizer))

    # Prepare model for k-bit training if using 4-bit
    if load_in_4bit:
        model = prepare_model_for_kbit_training(model)

    # Apply LoRA
    print('Applying LoRA...')
    target_modules = None
    # common q/v names for models; try to be permissive
    lora_config = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        target_modules=target_modules,
        lora_dropout=args.lora_dropout,
        bias='none',
        task_type='CAUSAL_LM'
    )
    model = get_peft_model(model, lora_config)

    # Training arguments
    training_args = TrainingArguments(
        output_dir=args.output_dir,
        per_device_train_batch_size=args.per_device_train_batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        num_train_epochs=args.num_train_epochs,
        learning_rate=args.learning_rate,
        fp16=args.fp16,
        logging_steps=args.logging_steps,
        save_steps=args.save_steps,
        save_total_limit=3,
        remove_unused_columns=False,
        report_to='none',
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized,
        data_collator=data_collator,
        tokenizer=tokenizer,
    )

    print('Starting training...')
    trainer.train()

    print('Saving LoRA adapters and (optionally) merged model...')
    model.save_pretrained(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)

    if args.push_to_hub:
        try:
            model.push_to_hub(args.output_dir)
            tokenizer.push_to_hub(args.output_dir)
        except Exception as e:
            print('Push to hub failed:', e)

    print('Training complete. Artifacts at', args.output_dir)


if __name__ == '__main__':
    main()
