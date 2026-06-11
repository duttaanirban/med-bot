import os
import re
import pandas as pd

BASE_DIR = os.path.dirname(__file__)
UNIFIED_DIR = os.path.join(BASE_DIR, 'data', 'cleaned_unified')
OUT_DIR = os.path.join(BASE_DIR, 'data', 'filtered')

# simple keyword list for medication-related content (expandable)
MED_KEYWORDS = [
    r"\bmedication\b",
    r"\bmedications\b",
    r"\bdrug\b",
    r"\bdrugs\b",
    r"\bprescription\b",
    r"\bside effect(s)?\b",
    r"\bdose\b",
    r"\bdosage\b",
    r"\bmg\b",
    r"\btablet(s)?\b",
    r"\bpill(s)?\b",
    r"\bantidepressant(s)?\b",
    r"\bSSRI(s)?\b",
    r"\bSNRI(s)?\b",
    r"\bbenzodiazepine(s)?\b",
    r"\bopioid(s)?\b",
    r"\bibuprofen\b",
    r"\bparacetamol\b",
    r"\bacetaminophen\b",
    r"\bconsult your doctor\b",
]


def score_text(text: str) -> int:
    if not isinstance(text, str):
        return 0
    s = text.lower()
    score = 0
    for kw in MED_KEYWORDS:
        if re.search(kw, s):
            score += 1
    return score


def load_unified_files(directory: str):
    dfs = []
    for fname in sorted(os.listdir(directory)):
        if fname.lower().endswith('.csv'):
            path = os.path.join(directory, fname)
            try:
                df = pd.read_csv(path)
                df['__source_file'] = fname
                dfs.append(df)
            except Exception as e:
                print(f"Failed to read {path}: {e}")
    if dfs:
        return pd.concat(dfs, ignore_index=True, sort=False)
    return pd.DataFrame()


def main(threshold: int = 1):
    if not os.path.isdir(UNIFIED_DIR):
        print(f"Unified dir not found: {UNIFIED_DIR}")
        return

    df = load_unified_files(UNIFIED_DIR)
    if df.empty:
        print("No unified files found to filter.")
        return

    # compute scores on 'text' and 'answer' columns
    df['score_text'] = df['text'].fillna('').astype(str).map(score_text)
    if 'answer' in df.columns:
        df['score_answer'] = df['answer'].fillna('').astype(str).map(score_text)
    else:
        df['score_answer'] = 0

    df['med_score'] = df['score_text'] + df['score_answer']

    # filter by threshold
    filtered = df[df['med_score'] >= threshold].copy()
    print(f"Found {len(filtered)} rows with med_score >= {threshold}")

    os.makedirs(OUT_DIR, exist_ok=True)
    combined_out = os.path.join(OUT_DIR, 'filtered_medication_tips.csv')
    filtered.to_csv(combined_out, index=False)
    print(f"Wrote combined filtered file to {combined_out}")

    # write per-source files
    per_src_dir = os.path.join(OUT_DIR, 'by_source')
    os.makedirs(per_src_dir, exist_ok=True)
    for src, g in filtered.groupby('source'):
        safe_src = re.sub(r"[^0-9A-Za-z_-]", '_', str(src))
        g.to_csv(os.path.join(per_src_dir, f"filtered_{safe_src}.csv"), index=False)
    print(f"Wrote {len(filtered.groupby('source'))} per-source files to {per_src_dir}")


if __name__ == '__main__':
    # small default threshold; you can expose args later
    main(threshold=1)
