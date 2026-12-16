"""Interpret a small subset of Python expressions without running model source."""
import ast
import operator
import re

BINARY = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
}
COMPARE = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
}
FUNCTIONS = {"min": min, "max": max, "abs": abs}


def parse(source):
    if not isinstance(source, str) or not 0 < len(source) <= 512:
        raise ValueError("Expected 1 to 512 characters")
    code = source.strip()
    fence = re.fullmatch(r"```(?:python|py)?\s*(.*?)\s*```", code, re.DOTALL)
    if fence:
        code = fence[1]
    elif re.fullmatch(r"`[^`]+`", code):
        code = code[1:-1].strip()
    try:
        root = ast.parse(code, mode="eval").body
    except (SyntaxError, RecursionError) as exc:
        raise ValueError("Expected one Python expression") from exc
    nodes = list(ast.walk(root))
    if len(nodes) > 100:
        raise ValueError("Expression too complex")
    for node in nodes:
        if isinstance(node, ast.Constant):
            checked(node.value)
        elif isinstance(node, ast.Name):
            if node.id != "x" and node.id not in FUNCTIONS:
                raise ValueError("Only x, min, max and abs are available")
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS or node.keywords:
                raise ValueError("Only positional min, max and abs calls are supported")
            if node.func.id == "abs" and len(node.args) != 1:
                raise ValueError("abs needs one argument")
            if node.func.id != "abs" and len(node.args) < 2:
                raise ValueError("min and max need at least two arguments")
        elif type(node) not in (*BINARY, *COMPARE, ast.Load, ast.BinOp, ast.UnaryOp,
                                ast.USub, ast.UAdd, ast.Compare, ast.IfExp):
            raise ValueError(f"Unsupported syntax: {type(node).__name__}")
    return root


def checked(value):
    if type(value) is not int or value.bit_length() > 128:
        raise ValueError("Expected an integer of at most 128 bits")
    return value


def calculate(root, x):
    """Walk the syntax tree with bounded integer operations and lazy branches."""
    def visit(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name) and node.id == "x":
            return checked(x)
        if isinstance(node, ast.UnaryOp):
            value = checked(visit(node.operand))
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp):
            left, right = checked(visit(node.left)), checked(visit(node.right))
            if isinstance(node.op, ast.Pow) and not 0 <= right <= 16:
                raise ValueError("Exponent outside 0 to 16")
            return checked(BINARY[type(node.op)](left, right))
        if isinstance(node, ast.Compare):
            left = checked(visit(node.left))
            for op, child in zip(node.ops, node.comparators):
                right = checked(visit(child))
                if not COMPARE[type(op)](left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.IfExp):
            return visit(node.body if visit(node.test) else node.orelse)
        if isinstance(node, ast.Call):
            return FUNCTIONS[node.func.id](*(checked(visit(arg)) for arg in node.args))
        raise ValueError("Expected an integer expression")

    return checked(visit(root))


def grade(source, cases):
    try:
        expression = parse(source)
    except ValueError as error:
        return [dict(input=x, expected=y, error=str(error), **{"pass": False}) for x, y in cases]
    rows = []
    for x, expected in cases:
        row = {"input": x, "expected": expected, "pass": False}
        try:
            row["actual"] = calculate(expression, x)
            row["pass"] = row["actual"] == expected
        except (ValueError, ArithmeticError) as error:
            row["error"] = str(error)
        rows.append(row)
    return rows
