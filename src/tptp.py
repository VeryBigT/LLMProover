import re
from dataclasses import dataclass

import requests
from html import unescape

from src.sympy_solver import structurally_equal

def to_tptp_problem(equation : str, solution : str) -> str:
    equation_parts = split_outside_parentheses(equation)
    tptp_text = ""
    for equation_part in equation_parts:
        if equation_part[0] == '(':
            equation_part = equation_part[1:-1]
        name = re.search(r"[a-z]+", equation_part).group(0)
        tptp_text += f'fof({name}_says, axiom,\n\t{equation_part}).\n'
    tptp_text += f'fof(conjecture, conjecture,\n\t{solution}).'
    return tptp_text

def run_tptp(problem_text: str,
             system="E---3.3.0",
             time_limit=10,
             verbosity="Full") -> str:
    url = "https://tptp.org/cgi-bin/SystemOnTPTPFormReply"
    fields = {
        "ProblemSource": "UPLOAD",
        "InputForm": "FOF",
        "SubmitButton": "RunSelectedSystems",
        "X2": verbosity,
        "QuietFlag": "-q01",
        "X2TPTP": "-S",
        "NoHTML": "1",
        f"System___{system}": system,
        f"TimeLimit___{system}": str(time_limit),
    }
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
    steps = text[text.find("fof("):text.rfind(").")+1].split('.')
    proof = Proof(list())
    for step in reversed(steps):
        step = re.sub(r" +", " ", step)
        step = re.sub(r"\n", "", step)
        step = step[step.find("(")+1:step.rfind(")")]
        parts = split_outside_parentheses(step, ',')
        name = parts[0]
        equation_type = parts[1]
        equation = parts[2].strip()
        origin = re.findall(r"([a-z]+_says|c_0_[0-9]+|conjecture|definition)",
                            parts[3])
        split = "split" in parts[3]
        proof.add_equation(Equation(name,equation_type,equation,origin,split))
    return str(proof)

@dataclass
class Equation:
    name: str
    type: str
    content: str
    origin: list
    split: bool

@dataclass
class Proof:
    equations: list

    def add_equation(self, eq: Equation) -> None:
        #if self.has(eq.content):
        #    return
        if len(self.equations) < 1:
            self.equations.append(eq)
        elif len(eq.origin) > 1:
            idx = self.rfind_origin(eq.name)
            if idx == -1:
                self.equations.append(eq)
            else:
                self.equations.insert(idx+1, eq)
        elif not eq.split:
            if eq.origin[0] == "definition":
                self.equations.append(eq)
                return
            self.update_names(eq.name, eq.origin[0])
            eq.name = eq.origin[0]
            idx = self.rfind(eq.name)
            if idx != -1:
                self.equations.insert(idx+1, eq)
                return
            idx = self.rfind_suffix(eq.name)
            if idx == -1:
                self.equations.append(eq)
                return
            other = self.equations[idx]
            if structurally_equal(other.content, eq.content):
                if other.split:
                    self.unsplit(other.name)
                    return
                if eq.type != "axiom" and eq.type != "conjecture":
                    self.equations[idx].type = eq.type
            else:
                self.equations.insert(idx+1, eq)
        # split
        else:
            split_number = 1
            old_name = eq.name
            while True:
                new_name = eq.origin[0] + f'_split_{split_number}'
                if self.rfind(new_name) != -1:
                    split_number += 1
                else:
                    break
            eq.name = new_name
            self.update_names(old_name, new_name)
            idx = self.rfind_suffix(eq.name)
            if idx != -1:
                self.equations.insert(idx+1, eq)
            else:
                self.equations.append(eq)

    def rfind(self, name: str) -> int:
        for i in range(len(self.equations)-1, -1, -1):
            if name == self.equations[i].name:
                return i
        return -1

    def rfind_suffix(self, name: str) -> int:
        for i in range(len(self.equations)-1, -1, -1):
            if name in self.equations[i].name:
                return i
        return -1

    def rfind_origin(self, name: str) -> int:
        for i in range(len(self.equations) - 1, -1, -1):
            if name in self.equations[i].origin:
                return i
        return -1

    def update_names(self, old: str, new: str) -> None:
        for eq in self.equations:
            if old in eq.name:
                idx = eq.name.find("_split")
                eq.name = new + (eq.name[idx:] if idx != -1 else "")
            for o in eq.origin:
                if old in o:
                    idx = o.find("_split")
                    eq.origin.remove(o)
                    eq.origin.append(new + (o[idx:] if idx != -1 else ""))

    def unsplit(self, name: str) -> None:
        for eq in self.equations:
            if name == eq.name:
                idx = eq.name.find("_split")
                eq.name = eq.name[:idx]
            for o in eq.origin:
                if o == name:
                    idx = o.find("_split")
                    eq.origin.remove(o)
                    eq.origin.append(o[:idx])

    def __str__(self) -> str:
        last_name = ""
        last_type = ""
        text = ""
        for eq in reversed(self.equations):
            # proof found
            if eq.content == "$false":
                text += (f'By combining {convert_name_list(eq.origin)} we get'
                         f' false and thus we found a proof that the '
                         f'conjecture was right.\n')
            elif eq.name == last_name:
                # negation
                if eq.type=="negated_conjecture" and last_type=="conjecture":
                    text += f'\tWe negate the conjecture and get: {eq.content}\n'
                # changed equation
                else:
                    text += (f'\tWe rewrite {"the conjecture" 
                    if ("conjecture" in eq.type) else eq.name} to: '
                             f'{eq.content}\n')
            # split equation
            elif eq.split:
                text += (f'\tWe split {eq.origin[0]} and get "{eq.name}": '
                         f'{eq.content}\n')
            # new axiom/conjecture
            elif len(eq.origin) == 1:
                if eq.type == "axiom":
                    text += f'The axiom "{eq.name}" is: {eq.content}\n'
                elif eq.origin[0] == "definition":
                    text += (f'We define the equation "{eq.name}" '
                             f'as: {eq.content}\n')
                else:
                    text += f'The equation "{eq.name}" is: {eq.content}\n'
            # new equation
            else:
                text += (f'From {convert_name_list(eq.origin)} we get the new '
                        f'equation "{eq.name}": {eq.content}\n')
            last_name = eq.name
            last_type = eq.type
        # rename c_0_x equations
        equation_suffix = 1
        while True:
            match = re.search(r"c_0_[0-9]+", text)
            if not match:
                break
            name = f'equation_{equation_suffix}'
            equation_suffix += 1
            text = text.replace(match.group(0), name)
        # rename epredX_Y variables
        variable_suffix = 1
        while True:
            match = re.search(r"epred[0-9]+_[0-9]+", text)
            if not match:
                break
            name = f'variable_{variable_suffix}'
            variable_suffix += 1
            text = text.replace(match.group(0), name)
        text = text.replace("$true","true").replace("$false","false")
        return text

def convert_name_list(names: list) -> str:
    if len(names) > 1:
        result = ", ".join(names[:-1]) + " and " + names[-1]
    elif names:
        result = names[0]
    else:
        result = ""
    return result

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
        elif ch == delimiter and depth == 0:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
    if current:
        part = "".join(current).strip()
        parts.append(part)
    return parts