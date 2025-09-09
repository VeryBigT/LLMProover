from sympy import *
import re
import ast

class SympyRewriter(ast.NodeTransformer):
    def visit_BinOp(self, node):
        self.generic_visit(node)
        if isinstance(node.op, ast.BitXor):  # ^
            return ast.Call(
                func=ast.Name(id="Xor", ctx=ast.Load()),
                args=[node.left, node.right],
                keywords=[]
            )
        if isinstance(node.op, ast.RShift):  # >>
            return ast.Call(
                func=ast.Name(id="Implies", ctx=ast.Load()),
                args=[node.left, node.right],
                keywords=[]
            )
        return node
    def visit_Compare(self, node):
        self.generic_visit(node)
        if isinstance(node.ops[0], ast.Eq):  # ==
            left = node.left
            right = node.comparators[0]
            return ast.Call(
                func=ast.Name(id="Equivalent", ctx=ast.Load()),
                args=[left, right],
                keywords=[]
            )
        return node

def preprocess(expr_str: str) -> str:
    # Replace E with E_
    expr_str = re.sub(r'\bE\b', 'E_', expr_str)
    # Parse Python AST
    tree = ast.parse(expr_str, mode="eval")
    tree = SympyRewriter().visit(tree)
    ast.fix_missing_locations(tree)
    # Compile AST back to source code string
    return ast.unparse(tree)

def preprocess_new(expr_str: str) -> str:
    # Replace E with E_
    expr_str = re.sub(r'\bE\b', 'E_', expr_str)
    expr_str = expr_str.replace('<~>', '^')  # zu BitXor
    expr_str = expr_str.replace('<=>', '==') # zu Eq
    expr_str = expr_str.replace('=>', '>>')  # zu RShift
    # Parse Python AST
    tree = ast.parse(expr_str, mode="eval")
    tree = SympyRewriter().visit(tree)
    ast.fix_missing_locations(tree)
    # Compile AST back to source code string
    return ast.unparse(tree)

def solve(equation):
    A, B, C, D, E_, F, G = symbols('A,B,C,D,E_,F,G')
    return to_dnf(preprocess(equation), simplify=True)

def solve_new(equation):
    A, B, C, D, E_, F, G = symbols('A,B,C,D,E_,F,G')
    return str(to_dnf(preprocess_new(equation), simplify=True)).replace("E_", "E")

#with open('../input/equations.txt', 'r', encoding='utf-8') as file:
#    lines = [line.strip() for line in file]
#    i = 0
#    for equation in lines:
#        i += 1
#        print(i, solve(equation))