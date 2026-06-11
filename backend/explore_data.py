import os
import sys
import argparse
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

def summarize_df(df: pd.DataFrame) -> str:
    lines = []
    lines.append(f"Shape: {df.shape}")
    lines.append("\nHead:")
    lines.append(df.head(5).to_string())
    lines.append("\nDtypes:")
    lines.append(df.dtypes.astype(str).to_string())
    try:
        lines.append("\nDescribe (numeric):")
        lines.append(df.describe(include=["number"]).to_string())
    except Exception:
        lines.append("\nDescribe (numeric): unavailable")
    try:
        lines.append("\nDescribe (object):")
        lines.append(df.describe(include=["object"]).to_string())
    except Exception:
        lines.append("\nDescribe (object): unavailable")
    lines.append("\nMissing values per column:")
    lines.append(df.isna().sum().to_string())
    lines.append("\nTotal missing: %d" % df.isna().sum().sum())
    return "\n".join(lines)


def explore_file(path: str, out_dir: str = None):
    print(f"\n=== Exploring: {path} ===")
    try:
        df = pd.read_csv(path)
    except Exception as e:
        print(f"Failed to read {path}: {e}")
        return
    summary = summarize_df(df)
    print(summary)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        base = os.path.splitext(os.path.basename(path))[0]
        out_path = os.path.join(out_dir, base + '_summary.txt')
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(summary)
        print(f"Wrote summary to {out_path}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Explore CSV files in backend/data')
    parser.add_argument('--file', '-f', help='Specific CSV filename to explore (relative to backend/data)')
    parser.add_argument('--out', '-o', help='Output directory for summary files (optional)')
    args = parser.parse_args()

    if not os.path.isdir(DATA_DIR):
        print(f"Data dir not found: {DATA_DIR}")
        sys.exit(1)

    files = []
    if args.file:
        candidate = os.path.join(DATA_DIR, args.file)
        if os.path.isfile(candidate):
            files = [candidate]
        else:
            print(f"File not found: {candidate}")
            sys.exit(1)
    else:
        # list CSVs
        for fname in sorted(os.listdir(DATA_DIR)):
            if fname.lower().endswith('.csv'):
                files.append(os.path.join(DATA_DIR, fname))

    if not files:
        print("No CSV files found in data directory.")
        sys.exit(0)

    for fp in files:
        explore_file(fp, args.out)
