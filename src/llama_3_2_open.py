import torch
from transformers import pipeline

model_id = "meta-llama/Llama-3.2-3B-Instruct"
pipe = pipeline(
    "text-generation",
    model=model_id,
    torch_dtype=torch.bfloat16,
    device_map="cuda:0",
)
messages = [
    {"role": "user", "content": """what is 11 * 11?
"""}
]

for i in range(10):
    output = pipe(messages,max_new_tokens=1024)
    print(f"Attempt {i+1}:", output[0]["generated_text"][-1]["content"])