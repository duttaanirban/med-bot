import os
import sys
from typing import List
import pandas as pd

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, 'data')
CLEAN_DIR = os.path.join(DATA_DIR, 'cleaned')
CLEAN_SAMPLES_DIR = os.path.join(DATA_DIR, 'cleaned_samples')
# unified outputs for downstream workflows
CLEAN_UNIFIED_DIR = os.path.join(DATA_DIR, 'cleaned_unified')

# unified schema we aim for: text, answer, label, source, source_file
UNIFIED_COLUMNS = ['text', 'answer', 'label', 'source', 'source_file']


def find_csv_files(directory: str) -> List[str]:
    return [os.path.join(directory, f) for f in sorted(os.listdir(directory)) if f.lower().endswith('.csv')]


def drop_unnamed_and_empty_columns(df: pd.DataFrame) -> pd.DataFrame:
    # drop columns with names like Unnamed: or that are entirely empty
    cols_before = set(df.columns)
    keep_mask = [not (str(c).lower().startswith('unnamed') or df[c].isna().all()) for c in df.columns]
    df = df.loc[:, keep_mask]
    dropped = cols_before - set(df.columns)
    if dropped:
        print(f"  Dropped columns: {dropped}")
    return df


def strip_whitespace(obj):
    if isinstance(obj, str):
        return obj.strip()
    return obj


def clean_df(df: pd.DataFrame) -> pd.DataFrame:
    # Drop fully empty columns & Unnamed
    df = drop_unnamed_and_empty_columns(df)

    # Strip whitespace from string columns (use .loc to avoid SettingWithCopy)
    str_cols = df.select_dtypes(include=['object']).columns
    for col in str_cols:
        df.loc[:, col] = df.loc[:, col].map(strip_whitespace)

    # Drop exact duplicate rows
    before = len(df)
    df = df.drop_duplicates()
    after = len(df)
    if before != after:
        print(f"  Dropped {before-after} duplicate rows")

    # Coerce numeric-like columns to numeric
    for col in df.columns:
        if df[col].dtype == object:
            coerced = pd.to_numeric(df[col], errors='coerce')
            num_count = coerced.notna().sum()
            if num_count / max(1, len(df)) > 0.5:
                df.loc[:, col] = coerced

    return df


def process_file(path: str):
    print(f"Processing {os.path.basename(path)}")
    try:
        df = pd.read_csv(path)
    except Exception as e:
        print(f"  Failed to read {path}: {e}")
        return

    report = {
        'rows_before': len(df),
        'cols_before': len(df.columns),
    }

    cleaned = clean_df(df)

    report['rows_after'] = len(cleaned)
    report['cols_after'] = len(cleaned.columns)

    # write cleaned csv
    os.makedirs(CLEAN_DIR, exist_ok=True)
    out_path = os.path.join(CLEAN_DIR, os.path.basename(path))
    cleaned.to_csv(out_path, index=False)
    print(f"  Wrote cleaned file to {out_path}")

    # write small sample
    os.makedirs(CLEAN_SAMPLES_DIR, exist_ok=True)
    sample_path = os.path.join(CLEAN_SAMPLES_DIR, os.path.basename(path))
    cleaned.head(200).to_csv(sample_path, index=False)
    print(f"  Wrote sample (first 200 rows) to {sample_path}")

    print(f"  Rows: {report['rows_before']} -> {report['rows_after']}, Cols: {report['cols_before']} -> {report['cols_after']}\n")

    # Now produce a unified representation for downstream tasks
    # We'll map common column names heuristically to the unified schema
    base_name = os.path.basename(path)
    lname = base_name.lower()

    # create unified DataFrame aligned with cleaned index
    unified = pd.DataFrame(index=cleaned.index, columns=UNIFIED_COLUMNS)

    def pick(*cols):
        for c in cols:
            if c in cleaned.columns:
                return cleaned[c]
        return None

    # Heuristic mappings per known dataset
    if 'depression' in lname or 'reddit' in lname:
        unified['text'] = pick('clean_text', 'text', 'comment')
        unified['label'] = pick('is_depression', 'label')
    elif 'empathetic' in lname:
        if 'Situation' in cleaned.columns and 'empathetic_dialogues' in cleaned.columns:
            unified['text'] = cleaned['Situation'].fillna('').astype(str) + '\n' + cleaned['empathetic_dialogues'].fillna('').astype(str)
        else:
            unified['text'] = pick('empathetic_dialogues', 'Situation', 'labels')
    elif 'go_emotions' in lname:
        unified['text'] = pick('word')
        unified['label'] = pick('emotion')
    elif 'jigsaw' in lname or 'toxic' in lname:
        # this file may not contain the raw text; keep id as placeholder and pack label columns
        unified['text'] = pick('id')
        label_cols = [c for c in cleaned.columns if c not in ('id',)]
        if label_cols:
            unified['label'] = cleaned[label_cols].apply(lambda r: ','.join([f"{c}:{r[c]}" for c in label_cols]), axis=1)
    elif 'medquad' in lname:
        unified['text'] = pick('question')
        unified['answer'] = pick('answer')
    elif 'quote' in lname or 'quotes' in lname:
        unified['text'] = pick('quote')
        unified['label'] = None
    else:
        obj_cols = cleaned.select_dtypes(include=['object']).columns.tolist()
        if obj_cols:
            unified['text'] = cleaned[obj_cols[0]]

    # fill source and source_file
    unified['source'] = 'Medical FAQ' if 'med' in lname or 'medquad' in lname else base_name.split('.')[0]
    unified['source_file'] = base_name

    # write unified CSV
    os.makedirs(CLEAN_UNIFIED_DIR, exist_ok=True)
    unified_out = os.path.join(CLEAN_UNIFIED_DIR, base_name)
    unified.to_csv(unified_out, index=False)
    print(f"  Wrote unified file to {unified_out}\n")


def main():
    if not os.path.isdir(DATA_DIR):
        print(f"Data directory not found: {DATA_DIR}")
        sys.exit(1)

    files = find_csv_files(DATA_DIR)
    if not files:
        print("No CSV files found to process.")
        return

    for fp in files:
        process_file(fp)


if __name__ == '__main__':
    main()
