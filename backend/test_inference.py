import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

def run_prompts(model_path, prompts):
    # Load tokenizer from the adapter directory (it may contain added tokens)
    tokenizer = AutoTokenizer.from_pretrained(model_path)

    # Load base model and resize token embeddings to match tokenizer
    base = AutoModelForCausalLM.from_pretrained('distilgpt2')
    base.resize_token_embeddings(len(tokenizer))

    # Load LoRA adapter onto the resized base model
    model = PeftModel.from_pretrained(base, model_path)
    model.eval()

    if torch.cuda.is_available():
        model.to('cuda')

    for p in prompts:
        inputs = tokenizer(p, return_tensors='pt')
        if torch.cuda.is_available():
            inputs = {k: v.to('cuda') for k, v in inputs.items()}
        out = model.generate(**inputs, max_new_tokens=50, do_sample=True, top_p=0.95, temperature=0.8)
        print('PROMPT:', p)
        print('OUTPUT:', tokenizer.decode(out[0], skip_special_tokens=True))
        print('-' * 60)

if __name__ == '__main__':
    prompts = [
        "Write a friendly reminder to take medication:",
        "What should someone do if they miss a dose of their medicine?",
        "Provide a short motivational quote about taking care of your health."
    ]
    run_prompts('backend/runs/distilgpt2-lora-sample', prompts)
