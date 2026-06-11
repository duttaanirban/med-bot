import os
import pandas as pd

BASE = os.path.dirname(__file__)
FILTERED = os.path.join(BASE, 'data', 'filtered', 'filtered_medication_tips.csv')
UNIFIED_DIR = os.path.join(BASE, 'data', 'cleaned_unified')

def print_filtered():
    if os.path.exists(FILTERED):
        df = pd.read_csv(FILTERED)
        print(f"Filtered file exists: {FILTERED} — rows={len(df)}")
        if len(df):
            print(df.head(20).to_string())
        return True
    return False


def compute_and_print_top(n=20):
    # compute scores directly from unified files
    if not os.path.isdir(UNIFIED_DIR):
        print(f"Unified dir not found: {UNIFIED_DIR}")
        return
    dfs = []
    for f in sorted(os.listdir(UNIFIED_DIR)):
        if f.lower().endswith('.csv'):
            p = os.path.join(UNIFIED_DIR, f)
            try:
                d = pd.read_csv(p)
                d['__source_file'] = f
                dfs.append(d)
            except Exception as e:
                print('failed read',p,e)
    if not dfs:
        print('no unified files')
        return
    df = pd.concat(dfs, ignore_index=True, sort=False)

    # lightweight scoring (same as filter script)
    import re
    kws = [r"\bmedication\b", r"\bmedications\b", r"\bdrug\b", r"\bdrugs\b", r"\bdose\b", r"\bdosage\b", r"\bmg\b", r"\bpill\b", r"\btablet\b", r"\bside effect\b", r"\bantidepressant\b", r"\bssri\b"]
    def score_text(s):
        if not isinstance(s, str):
            return 0
        s = s.lower()
        sc = 0
        for kw in kws:
            if re.search(kw, s):
                sc += 1
        return sc

    df['score_text'] = df['text'].fillna('').astype(str).map(score_text)
    if 'answer' in df.columns:
        df['score_answer'] = df['answer'].fillna('').astype(str).map(score_text)
    else:
        df['score_answer'] = 0
    df['med_score'] = df['score_text'] + df['score_answer']

    top = df.sort_values('med_score', ascending=False).head(n)
    print(f"Top {n} candidates by med_score:\n")
    if top.empty:
        print('No matches found')
    else:
        print(top[['__source_file','source','text','answer','med_score']].head(n).to_string())


if __name__ == '__main__':
    if not print_filtered():
        compute_and_print_top(20)
