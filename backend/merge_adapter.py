from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

def merge(adapter_dir, out_dir):
    # load tokenizer from adapter dir (it may have added tokens)
    tokenizer = AutoTokenizer.from_pretrained(adapter_dir)
    base = AutoModelForCausalLM.from_pretrained('distilgpt2')
    base.resize_token_embeddings(len(tokenizer))
    model = PeftModel.from_pretrained(base, adapter_dir)
    # merge and unload
    model = model.merge_and_unload()
    # Try to save using normal transformers save (disable safetensors safe-serializing on Windows
    # which can hit "user-mapped section open" errors). If that fails, fall back to torch save.
    try:
        model.save_pretrained(out_dir, safe_serialization=False)
        tokenizer.save_pretrained(out_dir)
        print('Merged model saved to', out_dir)
    except Exception as e:
        print('Warning: save_pretrained failed, attempting fallback save:', e)
        try:
            import os
            import torch
            os.makedirs(out_dir, exist_ok=True)
            # Save state dict as a torch checkpoint
            torch.save(model.state_dict(), os.path.join(out_dir, 'pytorch_model.bin'))
            tokenizer.save_pretrained(out_dir)
            print('Merged model state_dict saved to', out_dir)
        except Exception as e2:
            print('Failed to save merged model:', e2)
            raise

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--adapter_dir', default='backend/runs/distilgpt2-lora-sample')
    parser.add_argument('--out_dir', default='backend/runs/distilgpt2-lora-merged')
    args = parser.parse_args()
    merge(args.adapter_dir, args.out_dir)
