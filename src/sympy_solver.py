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

def normalize(expr):
    if isinstance(expr, And):
        args = [normalize(arg) for arg in expr.args]
        return And(*sorted(args, key=str))
    elif isinstance(expr, Or):
        args = [normalize(arg) for arg in expr.args]
        return Or(*sorted(args, key=str))
    elif isinstance(expr, Xor):
        args = [normalize(arg) for arg in expr.args]
        return Xor(*sorted(args, key=str))
    elif isinstance(expr, Equivalent):
        args = [normalize(arg) for arg in expr.args]
        return Equivalent(*sorted(args, key=str))
    elif isinstance(expr, Implies):
        return Implies(normalize(expr.args[0]), normalize(expr.args[1]))
    elif isinstance(expr, Not):
        return Not(normalize(expr.args[0]))
    else:
        return expr

def structurally_equal(e1: str, e2: str) -> bool:
    e1 = tptp_to_sympy(e1)
    e2 = tptp_to_sympy(e2)
    e1 = parse_expr(e1, evaluate=False)
    e2 = parse_expr(e2, evaluate=False)
    return normalize(e1) == normalize(e2)

def tptp_to_sympy(expr_str: str) -> str:
    expr_str = expr_str.replace('$true', 'true')
    expr_str = expr_str.replace('$false', 'false')
    expr_str = expr_str.replace('<~>', '^')  # zu BitXor
    expr_str = expr_str.replace('<=>', '==') # zu Eq
    expr_str = expr_str.replace('=>', '>>')  # zu RShift
    tree = ast.parse(expr_str, mode="eval")
    tree = SympyRewriter().visit(tree)
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)

def solve(equation: str) -> str:
    equation = tptp_to_sympy(equation)
    return str(to_dnf(equation, simplify=True))