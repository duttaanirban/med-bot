import os
import pandas as pd
import numpy as np
from sentence_transformers import SentenceTransformer
import argparse


BASE = os.path.dirname(__file__)
UNIFIED_DIR = os.path.join(BASE, 'data', 'cleaned_unified')
OUT_DIR = os.path.join(BASE, 'data', 'embeddings')

MODEL_NAME = 'all-MiniLM-L6-v2'


def load_unified_texts():
    dfs = []
    for f in sorted(os.listdir(UNIFIED_DIR)):
        if f.lower().endswith('.csv'):
            p = os.path.join(UNIFIED_DIR, f)
            try:
                d = pd.read_csv(p)
                d['__source_file'] = f
                dfs.append(d)
            except Exception as e:
                print('failed to read', p, e)
    if not dfs:
        return pd.DataFrame()
    return pd.concat(dfs, ignore_index=True, sort=False)


def main(batch_size=256, sample: int = None, save_every: int = 10000):
    os.makedirs(OUT_DIR, exist_ok=True)
    df = load_unified_texts()
    if df.empty:
        print('No unified data to embed')
        return

    if sample is not None and sample > 0 and sample < len(df):
        df = df.sample(n=sample, random_state=42).reset_index(drop=True)

    print(f'Loading model {MODEL_NAME}...')
    model = SentenceTransformer(MODEL_NAME)

    emb_files = []
    meta_chunks = []
    n = len(df)
    print(f'Embedding {n} texts in batches of {batch_size}, saving every {save_every} rows')

    for start in range(0, n, save_every):
        end = min(n, start + save_every)
        chunk = df.iloc[start:end]
        texts = chunk['text'].fillna('').astype(str).tolist()
        embeddings = model.encode(texts, batch_size=batch_size, show_progress_bar=True)

        # save this chunk embeddings
        chunk_idx = start // save_every
        emb_path = os.path.join(OUT_DIR, f'embeddings_part_{chunk_idx}.npy')
        np.save(emb_path, embeddings)
        emb_files.append(emb_path)

        # save metadata for this chunk
        meta = chunk[['__source_file', 'source', 'text', 'answer', 'label']].copy()
        meta['embedding_file'] = os.path.basename(emb_path)
        meta['embedding_index_offset'] = 0  # local index in the part file
        meta_chunks.append(meta)

        print(f'Wrote {embeddings.shape[0]} embeddings to {emb_path}')

    # concatenate metadata
    meta_path = os.path.join(OUT_DIR, 'metadata.csv')
    pd.concat(meta_chunks, ignore_index=True, sort=False).to_csv(meta_path, index=False)
    print(f'Wrote metadata to {meta_path}')


if __name__ == '__main__':
    main()
