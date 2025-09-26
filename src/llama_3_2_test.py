import torch
from transformers import pipeline
from src.sympy_solver import *
from src.TPTP import *

#def extract_names(text: str):
#    names = []
#    # 1. Fall: "You meet... Name1, Name2 and Name3"
#    match = re.search(r"You meet.*?:\s*(.+?)(?:\.|\n|$)", text[:text.find('.')], flags=re.IGNORECASE)
#    if match:
#        names_part = match.group(1)
#        names_part = names_part.replace(" and ", ", ")
#        names = [n.strip().lower() for n in names_part.split(",") if n.strip()]
#    if names:
#        return names
#    # 2. Fall: "Name1: ... Name2: ..."
#    for m in re.finditer(r"\b([A-Z][a-zA-Z0-9_]*)\s*:", text):
#        names.append(m.group(1).lower())
#    return names

model_id = "meta-llama/Llama-3.2-3B-Instruct"
pipe = pipeline(
    "text-generation",
    model=model_id,
    torch_dtype=torch.bfloat16,
    device_map="cuda:0",
)
#IDs = range(37)
IDs = {4,5,6,7,8,9,12,14,25,28}
attempts = 5
#system = "Duper---1.0"
system = "E---3.3.0"

with open('../input/problems.txt', 'r', encoding='utf-8') as file:
    problems = [line.strip() for line in file]
with open('../input/equations_new2.txt', 'r', encoding='utf-8') as file:
    equations = [line.strip() for line in file]

for ID in IDs:
    print("ID =", ID + 1)
    problem = problems[ID]
    print("Problem:\n", problem)
    equation = equations[ID]
    print("Equation:\n", equation)
    solution = solve(equation)
    print("Solution:\n", solution)
    #if not solution == "False":
    #    tptp = to_tptp_problem(equation, solution)
    #    print("TPTP:\n", tptp)
    #    proof = (f"Assume {solution} is the solution. "
    #             f"By negating it we can show that it has to be the solution as follows:\n")
    #    proof += run_tptp(tptp,system=system)
    #else:
    #    proof = "Problem is not solvable"
    #print("Proof:\n", proof)
    print("\n")

    messages = [
        {"role": "system", "content": """A very special island is inhabited only by knights and knaves. 
            Knights always tell the truth, and knaves always lie.
            The inhabitants know of the roles of all inhabitants.
            Your task is to determine whether the following inhabitants are knights or knaves."""
         },
        {"role": "user", "content": problems[ID]
                                    + "Formulate a proof based on the following output from a theorem prover:"
                                    #+ proof
        },
    ]
    #print("System prompt:\n", messages[0]["content"])
    #print("User prompt:\n", messages[1]["content"])
    #text = ""
    #for i in range(attempts):
    #    output = pipe(messages,max_new_tokens=1024)
    #    text += f"Attempt {i+1}:\n\n"
    #    text += output[0]["generated_text"][-1]["content"]
    #    text += "\n\n\n"
    #with open('../output/solutions_' + str(ID + 1) + '.txt', "w") as file:
    #    file.write(text)