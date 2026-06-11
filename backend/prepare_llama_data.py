"""
Convert existing generative pairs (prompt/response) to Alpaca/LLaMA instruction-tuning JSONL.
Produces:
 - backend/data/llama/alpaca_style.jsonl (full)
 - backend/data/llama/sample_50.jsonl (random sample)

Format per line: {"instruction": <prompt>, "input": "", "output": <response>}

This script is idempotent and uses the generated pairs file at
`backend/data/generative/generative_pairs.jsonl`.
"""
import os
import json
import random
from pathlib import Path

BASE = Path(__file__).parent
SRC = BASE / 'data' / 'generative' / 'generative_pairs.jsonl'
OUT_DIR = BASE / 'data' / 'llama'


def load_pairs(path):
    items = []
    if not path.exists():
        print('Source generative file not found:', path)
        return items
    with path.open('r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                prompt = obj.get('prompt') or obj.get('instruction') or obj.get('text')
                response = obj.get('response') or obj.get('output') or obj.get('answer')
                if prompt and response:
                    items.append({'instruction': prompt, 'input': '', 'output': response})
            except Exception as e:
                # skip malformed lines but print first few errors
                print('failed parse line:', e)
                continue
    return items


def write_jsonl(items, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + '\n')
    print(f'Wrote {len(items)} records to {path}')


def main(sample_n=50, seed=42):
    random.seed(seed)
    items = load_pairs(SRC)
    if not items:
        print('No items loaded; aborting')
        return
    # write full alpaca-style file
    full_out = OUT_DIR / 'alpaca_style.jsonl'
    write_jsonl(items, full_out)
    # write sample
    if len(items) <= sample_n:
        sample = items
    else:
        sample = random.sample(items, sample_n)
    sample_out = OUT_DIR / f'sample_{min(sample_n, len(items))}.jsonl'
    write_jsonl(sample, sample_out)


if __name__ == '__main__':
    main()
