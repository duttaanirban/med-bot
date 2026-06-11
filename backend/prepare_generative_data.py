import os
import json
import re
import argparse
import pandas as pd
from collections import OrderedDict

BASE = os.path.dirname(__file__)
UNIFIED_DIR = os.path.join(BASE, 'data', 'cleaned_unified')
OUT_DIR = os.path.join(BASE, 'data', 'generative')


def load_unified():
    dfs = []
    if not os.path.isdir(UNIFIED_DIR):
        return pd.DataFrame()
    for f in sorted(os.listdir(UNIFIED_DIR)):
        if f.lower().endswith('.csv'):
            p = os.path.join(UNIFIED_DIR, f)
            try:
                d = pd.read_csv(p)
                d['__source_file'] = f
                dfs.append(d)
            except Exception as e:
                print('failed read', p, e)
    if not dfs:
        return pd.DataFrame()
    return pd.concat(dfs, ignore_index=True, sort=False)


def extract_pairs(df: pd.DataFrame):
    pairs = []

    for fname, grp in df.groupby('__source_file'):
        lname = fname.lower()
        if 'medquad' in lname:
            # medquad: question -> answer
            for _, row in grp.iterrows():
                # medquad sometimes uses 'text' for the question column
                q = row.get('question') if 'question' in row else None
                if pd.isna(q) or not str(q).strip():
                    q = row.get('text')
                a = row.get('answer')
                if pd.notna(q) and pd.notna(a) and str(q).strip() and str(a).strip():
                    pairs.append((str(q).strip(), str(a).strip()))
        elif 'empathetic' in lname:
            # empathetic_dialogues: try to extract Customer/Agent pairs
            # Many rows contain concatenated 'Customer :...' and 'Agent :...'
            for _, row in grp.iterrows():
                # the dialogues are stored in 'text' in the unified file
                convo = row.get('empathetic_dialogues') if 'empathetic_dialogues' in row else None
                if pd.isna(convo) or not convo:
                    convo = row.get('text') if 'text' in row else ''
                if not pd.notna(convo):
                    convo = ''
                convo = str(convo)
                # normalize newlines and split
                lines = [l.strip() for l in re.split(r'[\r\n]+', convo) if l.strip()]
                # look for Customer -> Agent adjacent pairs; accept variations like 'Customer:' or 'Customer :'
                for i in range(len(lines) - 1):
                    m1 = re.match(r'^(customer)\s*[:\-]\s*(.*)$', lines[i], re.I)
                    m2 = re.match(r'^(agent)\s*[:\-]\s*(.*)$', lines[i+1], re.I)
                    if m1 and m2:
                        cust = m1.group(2).strip()
                        ag = m2.group(2).strip()
                        if cust and ag:
                            pairs.append((cust, ag))
                # also try to capture inline 'Customer : ... Agent : ...' on the same line
                inline_matches = re.findall(r'Customer\s*[:\-]\s*(.*?)\s+Agent\s*[:\-]\s*(.*)', convo, re.I | re.S)
                for cust, ag in inline_matches:
                    cust = cust.strip()
                    ag = ag.strip()
                    if cust and ag:
                        pairs.append((cust, ag))
        else:
            # fallback: if row has text and answer, use them
            for _, row in grp.iterrows():
                text = row.get('text')
                ans = row.get('answer')
                if pd.notna(text) and pd.notna(ans) and str(text).strip() and str(ans).strip():
                    pairs.append((str(text).strip(), str(ans).strip()))

    # dedupe while preserving order
    seen = set()
    uniq = []
    for q, a in pairs:
        key = (q, a)
        if key not in seen:
            seen.add(key)
            uniq.append({'prompt': q, 'response': a})
    return uniq


def write_jsonl(items, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'generative_pairs.jsonl')
    with open(path, 'w', encoding='utf-8') as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + '\n')
    print(f'Wrote {len(items)} pairs to {path}')


def split_and_write(items, train_frac=0.8, val_frac=0.1):
    n = len(items)
    n_train = int(n * train_frac)
    n_val = int(n * val_frac)
    train = items[:n_train]
    val = items[n_train:n_train + n_val]
    test = items[n_train + n_val:]

    out_dir = OUT_DIR
    os.makedirs(out_dir, exist_ok=True)
    for name, data in [('train.jsonl', train), ('val.jsonl', val), ('test.jsonl', test)]:
        p = os.path.join(out_dir, name)
        with open(p, 'w', encoding='utf-8') as f:
            for it in data:
                f.write(json.dumps(it, ensure_ascii=False) + '\n')
        print(f'Wrote {len(data)} to {p}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--train', type=float, default=0.8)
    parser.add_argument('--val', type=float, default=0.1)
    args = parser.parse_args()

    df = load_unified()
    if df.empty:
        print('No unified data found')
        return

    items = extract_pairs(df)
    print(f'Extracted {len(items)} unique prompt/response pairs')
    write_jsonl(items, OUT_DIR)
    split_and_write(items, train_frac=args.train, val_frac=args.val)


if __name__ == '__main__':
    main()
