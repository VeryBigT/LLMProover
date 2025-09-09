import re
import ast
import requests
from html import unescape

def to_tptp(names, equation, solution):
    if not names:
        names = ['inhabitant' + str(i) for i in range(1, count_variables(equation) + 1)]
    # A B C ... durch Namen austauschen
    symbols = ['A', 'B', 'C', 'D', 'E_', 'F', 'G']
    for i in range(len(names)):
        equation = re.sub(fr"\b({symbols[i]})\b", f'{names[i]}_is_knight', equation)
        solution = re.sub(fr"\b({symbols[i]})\b", f'{names[i]}_is_knight', str(solution))   #str() für eq1
    equation = convert_equation(equation)
    equation_parts = split_outside_parentheses(equation)
    tptp_text = ""
    for i in range(len(equation_parts)):
        tptp_text += f'fof({names[i]}_says, axiom,\n\t{equation_parts[i][1:-1]}).\n'
    tptp_text += f'fof(solution, conjecture,\n\t{solution}).'
    return tptp_text

def to_tptp_new(names, equation : str, solution : str):
    if not names:
        names = ['inhabitant' + str(i) for i in range(1, count_variables(equation) + 1)]
    equation = equation.replace("True", "$true").replace("False", "$false")
    solution = solution.replace("True", "$true").replace("False", "$false")
    # A B C ... durch Namen austauschen
    symbols = ['A', 'B', 'C', 'D', 'E', 'F', 'G']
    for i in range(len(names)):
        equation = re.sub(fr"\b({symbols[i]})\b", f'{names[i]}_is_knight', equation)
        solution = re.sub(fr"\b({symbols[i]})\b", f'{names[i]}_is_knight', solution)
    equation_parts = split_outside_parentheses(equation)
    tptp_text = ""
    for i in range(len(equation_parts)):
        if equation_parts[i][0] == '(':
            equation_parts[i] = equation_parts[i][1:-1]
        tptp_text += f'fof({names[i]}_says, axiom,\n\t{equation_parts[i]}).\n'
    tptp_text += f'fof(solution, conjecture,\n\t{solution}).'
    return tptp_text

def convert_equation(expr_str: str) -> str:
    tree = ast.parse(expr_str, mode="eval")
    tree = LogicRewriter().visit(tree)
    ast.fix_missing_locations(tree)
    result = ast.unparse(tree)
    return result.replace("^", "<~>")
    #return ast.unparse(tree)
    #return re.sub("^", "<~>", ast.unparse(tree))

class LogicRewriter(ast.NodeTransformer):
    def visit_Call(self, node):
        self.generic_visit(node)
        def format_arg(arg):
            s = ast.unparse(arg)
            if isinstance(arg, (ast.BinOp, ast.BoolOp)):
                return f"({s})"
            else:
                return s
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            if func_name == "Equivalent" and len(node.args) == 2:
                left = format_arg(node.args[0])
                right = format_arg(node.args[1])
                return ast.copy_location(
                    ast.Name(id=f"({left} <=> {right})", ctx=ast.Load()),
                    node
                )
            if func_name == "Xor" and len(node.args) == 2:
                left = format_arg(node.args[0])
                right = format_arg(node.args[1])
                return ast.copy_location(
                    ast.Name(id=f"({left} <~> {right})", ctx=ast.Load()),
                    node
                )
        return node

def count_variables(expr: str) -> int:
    variables = set()
    for m in re.finditer(r"\b([A-Z]_?|[A-Z])\b", expr):
        variables.add(m.group(0))
    return len(variables)

def split_outside_parentheses(expr: str, delimiter="&"):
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
        elif ch == delimiter and depth == 0:
            # Split nur, wenn wir NICHT in Klammern
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
    # Letzten Teil anhängen
    if current:
        part = "".join(current).strip()
        parts.append(part)
    return parts

def run_tptp(problem_text: str,
             systems=("E---3.3.0",),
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
    }
    for sys in systems:
        fields[f"System___{sys}"] = sys
        fields[f"TimeLimit___{sys}"] = str(time_limit)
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

    return text

def extract_szs_status(output_text: str):
    m = re.search(r"SZS status\s+([A-Za-z_]+)", output_text)
    return m.group(1) if m else None

def convert_name_list(list):
    if len(list) > 1:
        result = ", ".join(list[:-1]) + " and " + list[-1]
    elif list:
        result = list[0]
    else:
        result = ""
    return result


def formulate_sentence(name, equation_type, equation, origin):
    if equation == "fals":
        return f"The equations {origin} result in false. So we found a proof."
    elif equation == "tru":
        return f"The equations {origin} result in true. So we found no proof."
    if equation_type == "axiom" or equation_type == "conjecture":
        return f"The {equation_type} with the name {name} is {equation}.\n"
    elif origin == "":
        return f"We define the variable {equation[:equation.find('<')]} with equation {name} as follows: {equation}.\n"
    else:
        return f"From {origin} we get the {equation_type} equation: {equation}. We call it {name}.\n"



def extract_proof(text: str) -> str:
    #print(text)
    result = ""
    steps = text[text.find("fof("):text.rfind(").")+1].split('.')
    for step in steps:
        step = re.sub(r" +", " ", step)
        step = re.sub(r"\n", "", step)
        step = step[step.find("(")+1:step.rfind(")")]
        parts = split_outside_parentheses(step, ',')
        name = parts[0]
        equation_type = parts[1]
        equation = parts[2][1:-1].strip()
        origin = convert_name_list(re.findall(r"([a-z]+_says|c_0_[0-9]+|solution)", parts[3]))
        origin = origin.replace("c_0", "eq")
        result += formulate_sentence(name, equation_type, equation, origin)
        #print(parts)
    return result