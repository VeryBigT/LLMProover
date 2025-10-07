import torch
from transformers import pipeline
from src.sympy_solver import *
from src.tptp import *

model_id = "meta-llama/Llama-3.2-3B-Instruct"
pipe = pipeline(
    "text-generation",
    model=model_id,
    torch_dtype=torch.bfloat16,
    device_map="cuda:0",
)

IDs = {0,1,2,3,7,8,15,31,36}
attempts = 5
#system = "Duper---1.0"
system = "E---3.3.0"

with open('../input/problems.txt', 'r', encoding='utf-8') as file:
    problems = [line.strip() for line in file]
with open('../input/equations.txt', 'r', encoding='utf-8') as file:
    equations = [line.strip() for line in file]

for ID in IDs:
    print("ID =", ID + 1)
    problem = problems[ID]
    print("Problem:\n", problem)
    equation = equations[ID]
    print("Equation:\n", equation)
    solution = solve(equation)
    print("Solution:\n", solution)
    if not solution == "False":
        tptp = to_tptp_problem(equation, solution)
        print("TPTP:\n", tptp)
        proof = run_tptp(tptp,system=system)
    else:
        proof = "Nothing to proof."
    print("Proof:\n", proof)

    if solution == "False":
        solution_text = ("You should come to the conclusion that the Problem "
                         "is unsolvable.")
        proof_text = ""
    else:
        solution_text = f'\nYou should come the following solution:\n{solution}'
        proof_text = (f'\nStructure your answer based on the following '
                      f'proof:\n{proof}')

    messages = [
        {"role": "system",
         "content": ("A very special island is inhabited only by knights and "
                    "knaves. Knights always tell the truth, and knaves always "
                    "lie. The inhabitants know of the roles of all inhabitants."
                    " Your task is to determine whether the following "
                    "inhabitants are knights or knaves.")
        },
        # A
        #{"role": "user",
        # "content": problem
        #},
        # B
        #{"role": "user",
        # "content": problem + solution_text
        #},
        # C
        {"role": "user",
         "content": problem + solution_text + proof_text
        },
    ]
    print("System prompt:\n", messages[0]["content"])
    print("User prompt:\n", messages[1]["content"])
    print("\n")
    text = ""
    for i in range(attempts):
        output = pipe(messages,max_new_tokens=1024)
        text += f"Attempt {i+1}:\n\n"
        output = output[0]["generated_text"][-1]["content"]
        # sonderzeichen ersetzen
        output = output.replace("\u2227", "&")
        output = output.replace("\u2192", "=>")
        text += output
        text += "\n\n\n"
    print(text)
    with open('../output/solutions_' + str(ID + 1) + '_C.txt', "w") as file:
        file.write(text)