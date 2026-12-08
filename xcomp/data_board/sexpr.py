"""Minimal s-expression reader/writer for KiCad files (symbol libraries, schematics).

A parsed expression is a nested Python list. Atoms are either `Sym` (a bare
token, printed as is) or `str` (a quoted string, printed with quotes).
"""


class Sym(str):
    """A bare (unquoted) token."""
    __slots__ = ()


def parse(text):
    pos = 0
    n = len(text)
    stack = [[]]
    while pos < n:
        c = text[pos]
        if c in " \t\r\n":
            pos += 1
        elif c == "(":
            new = []
            stack[-1].append(new)
            stack.append(new)
            pos += 1
        elif c == ")":
            stack.pop()
            pos += 1
        elif c == '"':
            pos += 1
            out = []
            while text[pos] != '"':
                if text[pos] == "\\":
                    pos += 1
                    out.append({"n": "\n", "t": "\t"}.get(text[pos], text[pos]))
                else:
                    out.append(text[pos])
                pos += 1
            pos += 1
            stack[-1].append("".join(out))
        else:
            start = pos
            while pos < n and text[pos] not in " \t\r\n()":
                pos += 1
            stack[-1].append(Sym(text[start:pos]))
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("unbalanced s-expression")
    return stack[0][0]


def _atom(a):
    if isinstance(a, Sym):
        return str(a)
    if isinstance(a, str):
        return '"' + a.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(a, float):
        s = ("%.4f" % a).rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(a)


def dump(expr, indent=0):
    """Serialise; short lists on one line, long ones broken per child."""
    if not isinstance(expr, list):
        return _atom(expr)
    flat = "(" + " ".join(dump(e) for e in expr) + ")"
    if len(flat) <= 100 and all(not isinstance(e, list) or not any(isinstance(x, list) for x in e) for e in expr):
        return flat
    pad = "\t" * (indent + 1)
    head = []
    rest = list(expr)
    while rest and not isinstance(rest[0], list):
        head.append(_atom(rest.pop(0)))
    lines = ["(" + " ".join(head)]
    for e in rest:
        lines.append(pad + dump(e, indent + 1))
    lines.append("\t" * indent + ")")
    return "\n".join(lines)


def find(expr, name):
    """First child list whose head is `name`."""
    for e in expr:
        if isinstance(e, list) and e and e[0] == name:
            return e
    return None


def find_all(expr, name):
    return [e for e in expr if isinstance(e, list) and e and e[0] == name]
