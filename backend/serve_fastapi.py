import time
import logging
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
import torch
from .safety import is_safe

logging.basicConfig(level=logging.INFO)
app = FastAPI()

class GenRequest(BaseModel):
    prompt: str
    max_new_tokens: int = 64

# Simple in-memory rate limiter
REQ_COUNT = 0
REQ_RESET = time.time() + 60
MAX_PER_MIN = 60

def get_model():
    # Load model path from environment variable
    adapter_dir = os.environ.get('HF_MODEL', 'backend/runs/distilgpt2-lora-merged')
    try:
        tokenizer = AutoTokenizer.from_pretrained(adapter_dir)
        model = AutoModelForCausalLM.from_pretrained(adapter_dir)
        return tokenizer, model
    except Exception:
        # fallback to loading base + adapter
        tokenizer = AutoTokenizer.from_pretrained('distilgpt2')
        base = AutoModelForCausalLM.from_pretrained('distilgpt2')
        base.resize_token_embeddings(len(tokenizer))
        model = PeftModel.from_pretrained(base, 'backend/runs/distilgpt2-lora-sample')
        return tokenizer, model

TOKENIZER, MODEL = None, None

@app.on_event('startup')
def load():
    global TOKENIZER, MODEL
    TOKENIZER, MODEL = get_model()
    if torch.cuda.is_available():
        MODEL.to('cuda')


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.post('/generate')
def generate(req: GenRequest):
    global REQ_COUNT, REQ_RESET
    now = time.time()
    if now > REQ_RESET:
        REQ_COUNT = 0
        REQ_RESET = now + 60
    REQ_COUNT += 1
    if REQ_COUNT > MAX_PER_MIN:
        raise HTTPException(status_code=429, detail='Rate limit exceeded')

    safe, reason = is_safe(req.prompt)
    if not safe:
        raise HTTPException(status_code=400, detail=f'unsafe input: {reason}')

    # Format prompt as in training data
    system_prompt = "System: You are a helpful medical assistant chatbot. You can provide general health information, answer questions about symptoms, and offer wellness advice. However, you should always remind users that you are not a substitute for professional medical advice and they should consult a healthcare provider for serious health concerns. Be empathetic, clear, and informative in your responses."
    formatted_prompt = f"{system_prompt}\nUser: {req.prompt}\nAssistant:"
    inputs = TOKENIZER(formatted_prompt, return_tensors='pt')
    if torch.cuda.is_available():
        inputs = {k: v.to('cuda') for k, v in inputs.items()}
    gen = MODEL.generate(
        **inputs,
        max_new_tokens=req.max_new_tokens,
        temperature=0.8,
        top_p=0.95
    )
    out = TOKENIZER.decode(gen[0], skip_special_tokens=True)
    # Only return the answer after 'Assistant:'
    answer = out.split('Assistant:')[-1].strip()
    logging.info({'prompt': req.prompt, 'response_len': len(answer)})
    return {'text': answer}
