import torch
import re
from transformers import pipeline

from src.NLtoFOL import NLtoFOL
from src.sympy_solver import *
from src.TPTP import *

def extract_names(text: str):
    names = []
    # 1. Fall: "You meet... Name1, Name2 and Name3"
    match = re.search(r"You meet.*?:\s*(.+?)(?:\.|\n|$)", text[:text.find('.')], flags=re.IGNORECASE)
    if match:
        names_part = match.group(1)
        names_part = names_part.replace(" and ", ", ")
        names = [n.strip().lower() for n in names_part.split(",") if n.strip()]
    if names:
        return names
    # 2. Fall: "Name1: ... Name2: ..."
    for m in re.finditer(r"\b([A-Z][a-zA-Z0-9_]*)\s*:", text):
        names.append(m.group(1).lower())
    #if names:
    #    return names
    # 3. Fall: "... inhabitants, A and B"
    #for m in re.finditer(r"inhabitants?,\s*([A-Z](?:\s*and\s*[A-Z])?(?:,\s*[A-Z])*)", text, flags=re.IGNORECASE):
    #    names_part = m.group(1)
    #    names_part = names_part.replace(" and ", ", ")
    #    for n in names_part.split(","):
    #        n = n.strip().strip(".")
    #        if n:
    #            names.append(n.lower())
    return names

model_id = "meta-llama/Llama-3.2-3B-Instruct"
pipe = pipeline(
    "text-generation",
    model=model_id,
    torch_dtype=torch.bfloat16,
    device_map="cuda:0",
)
IDs = range(30,36)
attempts = 5

with open('../input/problems.txt', 'r', encoding='utf-8') as file:
    problems = [line.strip() for line in file]
with open('../input/equations_new.txt', 'r', encoding='utf-8') as file:
    equations = [line.strip() for line in file]

for ID in IDs:
    print("ID =", ID + 1)
    problem = problems[ID]
    print("Problem:\n", problem)
    equation = equations[ID]  #vorerst über ID
    print("Equation:\n", equation)
    names = extract_names(problem)
    solution = solve_new(equation)
    print("Solution:\n", solution)
    if not solution == "False":
        tptp = to_tptp_new(names, equation, solution)
        print("TPTP:\n", tptp)
        proof = extract_proof(run_tptp(tptp))
    else:
        proof = "Problem is not solvable"
    print("Proof:\n", proof)
    print("\n")

    messages = [
        {"role": "system", "content": """A very special island is inhabited only by knights and knaves. 
            Knights always tell the truth, and knaves always lie.
            The inhabitants know of the roles of all inhabitants.
            Your task is to determine if the following inhabitants are knights or knaves."""},
        {"role": "user", "content": problems[ID]
                                    + "Formulate a proof based on the following output from a theorem prover:"
                                    + proof},
    ]
    text = ""
    #tokens = []
    #for i in range(attempts):
    #    output = pipe(messages,max_new_tokens=1024)
    #    text += "Attempt " + str(i + 1) + ":\n\n"
    #    text += output[0]["generated_text"][-1]["content"]
    #    #tokens += output[0]["generated_tokens"][-1]["content"]
    #    text += "\n\n\n"
    #print(tokens)

    #with open('../output/new_solutions_' + str(ID + 1) + '.txt', "w") as file:
    #    file.write(text)