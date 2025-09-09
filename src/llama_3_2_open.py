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
    {"role": "user", "content": """ Suppose you visit the island of knights and knaves and wish to find out some 
    information such as whether there is gold on the island. You meet a native and ask him whether there is gold on the 
    island. All he replies is: “If I am a knight, then there is gold on the island.” From this, is it possible to tell 
    whether there is gold, and whether he is a knight or a knave?
"""}
]

output = pipe(messages,max_new_tokens=1024)
print(output[0]["generated_text"][-1]["content"])