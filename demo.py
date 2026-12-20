import argparse
import json
import time

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig

cfg = json.load(open("configs/final_config.json", encoding="utf-8"))
parser = argparse.ArgumentParser()
parser.add_argument("complaint")
parser.add_argument("--adapter", default=f"adapters/lora_r{cfg['lora']['r']}_s0")
parser.add_argument("--temperature", type=float, default=0.0)
parser.add_argument("--max_new_tokens", type=int, default=cfg["max_new_tokens"])
parser.add_argument("--no_adapter", action="store_true")
args = parser.parse_args()

start = time.perf_counter()
tok = AutoTokenizer.from_pretrained(cfg["model"])
model = AutoModelForCausalLM.from_pretrained(cfg["model"], dtype=torch.float32)
if not args.no_adapter:
    model = PeftModel.from_pretrained(model, args.adapter).merge_and_unload()   # LoRA folded into the weights
model.eval()
print(f"model ready in {time.perf_counter() - start:.1f} s ({'base model' if args.no_adapter else args.adapter})")

messages = [{"role": "system", "content": cfg["system_prompt"]}, {"role": "user", "content": args.complaint}]
prompt = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
enc = tok(prompt, return_tensors="pt", add_special_tokens=False)
settings = {"max_new_tokens": args.max_new_tokens, "eos_token_id": model.generation_config.eos_token_id,
            "pad_token_id": tok.pad_token_id, "do_sample": args.temperature > 0}
if args.temperature > 0:
    settings["temperature"] = args.temperature

start = time.perf_counter()
with torch.no_grad():
    out = model.generate(**enc, generation_config=GenerationConfig(**settings))
text = tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True)
print("\n" + text)
try:
    fields, _ = json.JSONDecoder().raw_decode(text.lstrip())
    print("\nvalid JSON:", json.dumps(fields, ensure_ascii=False))
except json.JSONDecodeError:
    print("\nvalid JSON: no")
print(f"({time.perf_counter() - start:.1f} s to generate)")
