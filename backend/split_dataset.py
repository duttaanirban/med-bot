import os
import argparse
from typing import Tuple
import pandas as pd
import math

BASE = os.path.dirname(__file__)
UNIFIED_DIR = os.path.join(BASE, 'data', 'cleaned_unified')
OUT_DIR = os.path.join(BASE, 'data', 'splits')


def load_unified() -> pd.DataFrame:
    dfs = []
    if not os.path.isdir(UNIFIED_DIR):
        raise FileNotFoundError(f"Unified dir not found: {UNIFIED_DIR}")
    for fname in sorted(os.listdir(UNIFIED_DIR)):
        if fname.lower().endswith('.csv'):
            path = os.path.join(UNIFIED_DIR, fname)
            try:
                df = pd.read_csv(path)
                df['__source_file'] = fname
                dfs.append(df)
            except Exception as e:
                print('failed to read', path, e)
    if not dfs:
        return pd.DataFrame()
    return pd.concat(dfs, ignore_index=True, sort=False)


def stratified_split(df: pd.DataFrame, label_col: str, seed: int, frac_train: float, frac_val: float, frac_test: float) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    # If label_col present, perform group-wise splits to preserve distribution.
    rng = seed
    if label_col in df.columns and df[label_col].notna().any():
        parts = []
        train_list = []
        val_list = []
        test_list = []
        for label, group in df.groupby(label_col):
            n = len(group)
            # shuffle
            grp = group.sample(frac=1, random_state=rng)
            n_train = int(math.floor(frac_train * n))
            n_val = int(math.floor(frac_val * n))
            # ensure at least 1 in splits when possible
            if n_train == 0 and n >= 1:
                n_train = 1
            if n_val == 0 and n - n_train >= 1 and frac_val > 0:
                n_val = 1
            n_test = n - n_train - n_val
            if n_test < 0:
                # adjust
                n_test = 0
            train_list.append(grp.iloc[:n_train])
            val_list.append(grp.iloc[n_train:n_train + n_val])
            test_list.append(grp.iloc[n_train + n_val: n_train + n_val + n_test])

        train = pd.concat(train_list, ignore_index=True, sort=False) if train_list else pd.DataFrame()
        val = pd.concat(val_list, ignore_index=True, sort=False) if val_list else pd.DataFrame()
        test = pd.concat(test_list, ignore_index=True, sort=False) if test_list else pd.DataFrame()
    else:
        # random split without stratification
        df_shuffled = df.sample(frac=1, random_state=rng).reset_index(drop=True)
        n = len(df_shuffled)
        n_train = int(math.floor(frac_train * n))
        n_val = int(math.floor(frac_val * n))
        train = df_shuffled.iloc[:n_train]
        val = df_shuffled.iloc[n_train:n_train + n_val]
        test = df_shuffled.iloc[n_train + n_val:]

    return train, val, test


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--train', type=float, default=0.8)
    parser.add_argument('--val', type=float, default=0.1)
    parser.add_argument('--test', type=float, default=0.1)
    parser.add_argument('--label-col', type=str, default='label', help='Column to stratify on (if available)')
    parser.add_argument('--source', type=str, default=None, help='Optional source filter to include only rows from a given source')
    args = parser.parse_args()

    df = load_unified()
    if df.empty:
        print('No unified data to split')
        return

    if args.source:
        df = df[df['source'] == args.source].copy()

    # normalize label column to string for stratify if exists
    if args.label_col in df.columns:
        df[args.label_col] = df[args.label_col].astype(str)

    train, val, test = stratified_split(df, args.label_col, args.seed, args.train, args.val, args.test)

    os.makedirs(OUT_DIR, exist_ok=True)
    train_path = os.path.join(OUT_DIR, 'train.csv')
    val_path = os.path.join(OUT_DIR, 'val.csv')
    test_path = os.path.join(OUT_DIR, 'test.csv')
    train.to_csv(train_path, index=False)
    val.to_csv(val_path, index=False)
    test.to_csv(test_path, index=False)

    print(f"Wrote splits to {OUT_DIR}")
    print(f"Train: {len(train)}, Val: {len(val)}, Test: {len(test)}")


if __name__ == '__main__':
    main()
