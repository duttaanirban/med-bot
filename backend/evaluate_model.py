import json
from datasets import load_dataset
from transformers import AutoTokenizer
from peft import PeftModel
from transformers import AutoModelForCausalLM
import torch

def load_pairs(file):
    ds = load_dataset('json', data_files=file, split='train')
    return ds

def generate_responses(adapter_dir, sample_file, max_new_tokens=64):
    tokenizer = AutoTokenizer.from_pretrained(adapter_dir)
    # Try to load as merged model first
    try:
        model = AutoModelForCausalLM.from_pretrained(adapter_dir)
    except Exception:
        # Fallback to LoRA adapter
        base = AutoModelForCausalLM.from_pretrained('distilgpt2')
        base.resize_token_embeddings(len(tokenizer))
        from peft import PeftModel
        model = PeftModel.from_pretrained(base, adapter_dir)
    if torch.cuda.is_available():
        model.to('cuda')

    ds = load_pairs(sample_file)
    results = []
    for ex in ds.select(range(min(200, len(ds)))):
        instr = ex.get('instruction') or ex.get('prompt') or ex.get('text', '')
        out = ex.get('output') or ex.get('response') or ex.get('answer', '')
        prompt = f"### Instruction:\n{instr}\n\n### Response:\n"
        inputs = tokenizer(prompt, return_tensors='pt')
        if torch.cuda.is_available():
            inputs = {k: v.to('cuda') for k, v in inputs.items()}
        gen = model.generate(**inputs, max_new_tokens=max_new_tokens)
        pred = tokenizer.decode(gen[0], skip_special_tokens=True)
        results.append({'prompt': instr, 'target': out, 'pred': pred})
    return results

def save_report(results, out_file='backend/model_eval_report.json'):
    with open(out_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print('Report written to', out_file)

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--adapter_dir', default='backend/runs/distilgpt2-lora-sample')
    parser.add_argument('--sample_file', default='backend/data/llama/alpaca_style.jsonl')
    parser.add_argument('--out', default='backend/model_eval_report.json')
    args = parser.parse_args()

    print('Generating sample responses...')
    res = generate_responses(args.adapter_dir, args.sample_file)
    save_report(res, args.out)
