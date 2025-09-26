from sympy import *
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
    expr_str = expr_str.replace('$true', 'True').replace('$false', 'False')
    expr_str = expr_str.replace('<~>', '^')  # zu BitXor
    expr_str = expr_str.replace('<=>', '==') # zu Eq
    expr_str = expr_str.replace('=>', '>>')  # zu RShift
    # Parse Python AST
    tree = ast.parse(expr_str, mode="eval")
    tree = SympyRewriter().visit(tree)
    ast.fix_missing_locations(tree)
    # Compile AST back to source code string
    return ast.unparse(tree)

def solve(equation: str) -> str:
    equation = preprocess(equation)
    #print("Sympy:", equation)
    return str(to_dnf(equation, simplify=True))

print(solve("(sue_is_knight <=> ~mel_is_knight) & (bozo_is_knight <=> ~~mel_is_knight) & (mel_is_knight <=> (sue_is_knight <~> bozo_is_knight))"))
print(solve("(sue_is_knight <=> (sue_is_knight <=> ~mel_is_knight)) & (bozo_is_knight <=> ~~mel_is_knight) & (mel_is_knight <=> (sue_is_knight <~> bozo_is_knight))"))

#with open('../input/equations.txt', 'r', encoding='utf-8') as file:
#    lines = [line.strip() for line in file]
#    i = 0
#    for equation in lines:
#        i += 1
#        print(i, solve(equation))