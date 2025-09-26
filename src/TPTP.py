import re
import requests
from html import unescape

def to_tptp_problem(equation : str, solution : str) -> str:
    equation_parts = split_outside_parentheses(equation)
    tptp_text = ""
    for equation_part in equation_parts:
        if equation_part[0] == '(':
            equation_part = equation_part[1:-1]
        name = re.search(r"[a-z]+", equation_part).group(0)
        tptp_text += f'fof({name}_says, axiom,\n\t{equation_part}).\n'
    tptp_text += f'fof(solution, conjecture,\n\t{solution}).'
    return tptp_text

def run_tptp(problem_text: str,
             system="E---3.3.0",
             time_limit=10,
             verbosity="Full") -> str:
    url = "https://tptp.org/cgi-bin/SystemOnTPTPFormReply"
    fields = {
        "ProblemSource": "UPLOAD",     # wir tun so, als hätten wir eine Datei hochgeladen
        "InputForm": "FOF",
        "SubmitButton": "RunSelectedSystems",
        "X2": verbosity,
        "QuietFlag": "-q01",
        "X2TPTP": "-S",
        "NoHTML": "1",
        f"System___{system}": system,
        f"TimeLimit___{system}": str(time_limit),
    }
    # Multipart: eine "Datei" anhängen
    files = {k: (None, v) for k, v in fields.items()}
    files["UPLOADProblem"] = ("problem.p", problem_text)
    resp = requests.post(url, files=files, timeout=time_limit + 60)
    resp.raise_for_status()
    text = resp.text
    if "<html" in text.lower():
        text = re.sub(r"<[^>]+>", "", text)
        text = unescape(text)
    err = re.search(r"ERROR:\s*(.+)", text)
    if err:
        raise RuntimeError(f"TPTP-server sends error: {err.group(1).strip()}")
    return extract_proof(text, system)

def extract_proof(text: str, system="E---3.3.0") -> str:
    match system:
        case "E---3.3.0":
            return extract_proof_e(text)
        case "Duper---1.0":
            return extract_proof_duper(text)
        case _:
            return "prover not supported!"

def extract_proof_duper(text: str) -> str:
    return text

def extract_proof_e(text: str) -> str:
    result = ""
    steps = text[text.find("fof("):text.rfind(").")+1].split('.')
    for step in steps:
        step = re.sub(r" +", " ", step)
        step = re.sub(r"\n", "", step)
        step = step.replace("c_0", "equation")
        step = step[step.find("(")+1:step.rfind(")")]
        parts = split_outside_parentheses(step, ',')
        name = parts[0]
        equation_type = parts[1]
        equation = parts[2].strip()
        origin = convert_name_list(re.findall(r"([a-z]+_says|equation_[0-9]+|solution)", parts[3]))
        result += formulate_sentence(name, equation_type, equation, origin)
    return result

def convert_name_list(names: list) -> str:
    if len(names) > 1:
        result = ", ".join(names[:-1]) + " and " + names[-1]
    elif names:
        result = names[0]
    else:
        result = ""
    return result

def formulate_sentence(name: str, equation_type: str, equation: str, origin: str) -> str:
    if equation == "$false":
        return f"The equations {origin} result in false. So we found a proof."
    elif equation == "$true":
        return f"The equations {origin} result in true. So we found no proof."
    if equation_type == "axiom" or equation_type == "conjecture":
        return f"The {equation_type} with the name {name} is {equation}.\n"
    elif origin == "":
        return f"We define the variable {equation[:equation.find('<')]} with equation {name} as follows: {equation}.\n"
    else:
        return f"From {origin} we get the {equation_type} equation: {equation}. We call it {name}.\n"

def split_outside_parentheses(expr: str, delimiter="&") -> list:
    parts = []
    current = []
    depth = 0
    for ch in expr:
        if ch == "(":
            depth += 1
            current.append(ch)
        elif ch == ")":
            depth -= 1
            current.append(ch)
        # Split bei delimiter, wenn NICHT in Klammern
        elif ch == delimiter and depth == 0:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
    # Letzten Teil anhängen
    if current:
        part = "".join(current).strip()
        parts.append(part)
    return parts