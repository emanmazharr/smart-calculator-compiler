import re, math, time, random, tkinter as tk
from tkinter import ttk, filedialog, messagebox

# =====================================================================
#  SMART CALCULATOR COMPILER  -  Compiler Construction Project
#  Lexer > Parser > Semantic > Intermediate Code > Optimizer
#  > Code Generator > Virtual Machine
#  Needs only Python 3.   Run:  python smart_compiler_final.py
# =====================================================================

class Err(Exception):
    def __init__(s, msg, pos=(1, 1), phase="Error"):
        super().__init__(msg)
        s.msg, (s.line, s.col), s.phase = msg, pos, phase

def fmt(v):
    if abs(v) < 1e-12: return "0"
    return str(int(v)) if float(v).is_integer() and abs(v) < 1e15 else f"{v:.10g}"

def fact(x):
    if x < 0 or x != int(x) or x > 170:
        raise ValueError("fact() needs a whole number from 0 to 170")
    return math.factorial(int(x))

CONST = {"pi": math.pi, "e": math.e}
FN = {"sin": (1, 1, math.sin), "cos": (1, 1, math.cos), "tan": (1, 1, math.tan),
      "sqrt": (1, 1, math.sqrt), "abs": (1, 1, abs), "log": (1, 1, math.log10),
      "ln": (1, 1, math.log), "exp": (1, 1, math.exp), "pow": (2, 2, math.pow),
      "fact": (1, 1, fact), "max": (2, None, max), "min": (2, None, min)}

KEYWORDS = ("if", "else", "while", "print")
RELOPS = ("<", ">", "<=", ">=", "==", "!=")
OPN = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD", "^": "POW",
       "<": "LT", ">": "GT", "<=": "LE", ">=": "GE", "==": "EQ", "!=": "NE"}
SYM = {v: k for k, v in OPN.items()}
CALC = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b,
        "/": lambda a, b: a / b, "%": lambda a, b: a % b, "^": math.pow,
        "<": lambda a, b: float(a < b), ">": lambda a, b: float(a > b),
        "<=": lambda a, b: float(a <= b), ">=": lambda a, b: float(a >= b),
        "==": lambda a, b: float(a == b), "!=": lambda a, b: float(a != b)}
def binop(op, a, b): return CALC[op](a, b)

# ---------- PHASE 1: LEXER ----------   token = (kind, value, line, column)
def lex(src):
    toks, line = [], 1
    pattern = re.compile(r"(?P<nl>\n)|(?P<skip>[^\S\n]+|#[^\n]*)|(?P<num>\d+\.?\d*|\.\d+)"
                         r"|(?P<id>[A-Za-z_]\w*)|(?P<op><=|>=|==|!=|[-+*/%^()<>=,;{}])|(?P<bad>.)")
    start = 0
    for m in pattern.finditer(src):
        kind, text, col = m.lastgroup, m.group(), m.start() - start + 1
        if kind == "nl": line += 1; start = m.end()
        elif kind == "num": toks.append(("num", float(text), line, col))
        elif kind == "id": toks.append((text if text in KEYWORDS else "id", text, line, col))
        elif kind == "op": toks.append((text, text, line, col))
        elif kind == "bad": raise Err(f"unexpected character '{text}'", (line, col), "Lexer")
    toks.append(("end", "", line, len(src) - start + 1))
    return toks

# ---------- PHASE 2: PARSER (recursive descent -> AST) ----------
class Parser:
    def __init__(s, t): s.t, s.i = t, 0
    def pk(s, k=0): return s.t[min(s.i + k, len(s.t) - 1)]
    def at(s, k=0): return s.pk(k)[2], s.pk(k)[3]
    def eat(s, kind=None):
        t = s.pk()
        if kind and t[0] != kind:
            raise Err(f"expected '{kind}' but found '{t[1] or 'end'}'", s.at(), "Parser")
        s.i += 1
        return t
    def program(s):
        out = s.statements()
        if s.pk()[0] != "end": raise Err(f"unexpected '{s.pk()[1]}'", s.at(), "Parser")
        return out
    def statements(s):
        out = []
        while s.pk()[0] not in ("end", "}"):
            if s.pk()[0] == ";": s.eat(); continue
            st = s.stmt(); out.append(st)
            if st[0] not in ("if", "while") and s.pk()[0] not in (";", "}", "end"):
                raise Err(f"expected ';' before '{fmt(s.pk()[1]) if s.pk()[0] == 'num' else s.pk()[1]}'", s.at(), "Parser")
        return out
    def block(s):
        s.eat("{"); b = s.statements(); s.eat("}")
        return b
    def stmt(s):
        k = s.pk()[0]
        if k in ("if", "while"):
            s.eat(); s.eat("("); c = s.cond(); s.eat(")")
            body = s.block()
            if k == "while": return ("while", c, body)
            other = []
            if s.pk()[0] == "else":
                s.eat()
                other = [s.stmt()] if s.pk()[0] == "if" else s.block()
            return ("if", c, body, other)
        if k == "print": s.eat(); return ("print", s.cond())
        if k == "id" and s.pk(1)[0] == "=":
            pos = s.at(); n = s.eat()[1]; s.eat()
            return ("set", n, s.cond(), s.depth() == 0, pos)
        return ("print", s.cond())
    def depth(s):          # how many { } blocks we are inside
        return sum((t[0] == "{") - (t[0] == "}") for t in s.t[:s.i])
    def cond(s):
        l = s.expr()
        if s.pk()[0] in RELOPS:
            pos = s.at(); op = s.eat()[0]; l = ("bin", op, l, s.expr(), pos)
        return l
    def expr(s):
        l = s.term()
        while s.pk()[0] in ("+", "-"):
            pos = s.at(); op = s.eat()[0]; l = ("bin", op, l, s.term(), pos)
        return l
    def term(s):
        l = s.unary()
        while s.pk()[0] in ("*", "/", "%"):
            pos = s.at(); op = s.eat()[0]; l = ("bin", op, l, s.unary(), pos)
        return l
    def unary(s):
        if s.pk()[0] == "-": s.eat(); return ("neg", s.unary())
        if s.pk()[0] == "+": s.eat(); return s.unary()
        return s.power()
    def power(s):
        b = s.primary()
        if s.pk()[0] == "^":
            pos = s.at(); s.eat(); return ("bin", "^", b, s.unary(), pos)
        return b
    def primary(s):
        pos = s.at(); t = s.eat()
        if t[0] == "num": return ("num", t[1])
        if t[0] == "id":
            if s.pk()[0] == "(":
                s.eat(); a = []
                if s.pk()[0] != ")":
                    a.append(s.cond())
                    while s.pk()[0] == ",": s.eat(); a.append(s.cond())
                s.eat(")")
                return ("call", t[1], a, pos)
            return ("var", t[1], pos)
        if t[0] == "(":
            e = s.cond(); s.eat(")"); return e
        raise Err(f"unexpected '{t[1] or 'end of input'}'", pos, "Parser")

def kids(n):
    k = n[0]
    if k == "neg" or k == "print": return [n[1]]
    if k == "bin": return [n[2], n[3]]
    if k == "call": return n[2]
    if k == "set": return [n[2]]
    if k == "while": return [n[1], ("block", "do", n[2])]
    if k == "if": return [n[1], ("block", "then", n[2])] + ([("block", "else", n[3])] if n[3] else [])
    if k == "block": return n[2]
    return []

def label(n):
    k = n[0]
    if k == "num": return fmt(n[1])
    if k in ("var", "bin", "block"): return n[1]
    if k == "call": return f"{n[1]}()"
    if k == "set": return f"{n[1]} ="
    return "NEG" if k == "neg" else k

# ---------- PHASE 3: SEMANTIC ANALYSIS + SYMBOL TABLE ----------
def analyze(stmts, mem):
    table = {k: {"line": "earlier", "set": 0, "used": 0} for k in mem if k != "ans"}
    def expr(n, known):
        k = n[0]
        if k == "var":
            if n[1] in CONST: return
            if n[1] not in known: raise Err(f"variable '{n[1]}' may not have a value here", n[2], "Semantic")
            if n[1] in table: table[n[1]]["used"] += 1
        elif k == "neg": expr(n[1], known)
        elif k == "bin":
            expr(n[2], known); expr(n[3], known)
            if n[1] in ("/", "%") and n[3] == ("num", 0.0): raise Err("division by zero", n[4], "Semantic")
        elif k == "call":
            if n[1] not in FN: raise Err(f"unknown function '{n[1]}'", n[3], "Semantic")
            lo, hi, _ = FN[n[1]]
            if len(n[2]) < lo or (hi and len(n[2]) > hi):
                raise Err(f"{n[1]}() got {len(n[2])} argument(s)", n[3], "Semantic")
            for a in n[2]: expr(a, known)
    def block(items, known):
        for x in items:
            k = x[0]
            if k == "set":
                if x[1] in CONST or x[1] == "ans": raise Err(f"cannot assign to '{x[1]}'", x[4], "Semantic")
                expr(x[2], known)
                table.setdefault(x[1], {"line": x[4][0], "set": 0, "used": 0})["set"] += 1
                known.add(x[1])
                if x[3]: known.add("ans")
            elif k == "print": expr(x[1], known); known.add("ans")
            elif k == "while": expr(x[1], known); block(x[2], set(known))
            else:
                expr(x[1], known)
                a, b = set(known), set(known)
                block(x[2], a); block(x[3], b)
                known |= a & b              # defined only if BOTH branches define it
    block(stmts, set(mem))
    return table

# ---------- PHASE 4: INTERMEDIATE CODE (quadruples) ----------
def quads(stmts):
    out, temps, labels = [], [0], [0]
    def temp(): temps[0] += 1; return f"t{temps[0]}"
    def lab(): labels[0] += 1; return f"L{labels[0]}"
    def q(op, a="", b="", r=""): out.append((op, a, b, r))
    def val(n):
        k = n[0]
        if k == "num": return fmt(n[1])
        if k == "var": return n[1]
        if k == "neg": a = val(n[1]); r = temp(); q("neg", a, "", r); return r
        if k == "bin":
            a, b = val(n[2]), val(n[3]); r = temp(); q(n[1], a, b, r); return r
        args = [val(x) for x in n[2]]
        for a in args: q("param", a)
        r = temp(); q("call", n[1], str(len(args)), r); return r
    def block(items):
        for x in items:
            k = x[0]
            if k == "set":
                q("=", val(x[2]), "", x[1])
                if x[3]: q("print", x[1])
            elif k == "print": q("print", val(x[1]))
            elif k == "while":
                top, end = lab(), lab()
                q("label", r=top); q("ifFalse", val(x[1]), "", end); block(x[2])
                q("goto", r=top); q("label", r=end)
            else:
                other, end = lab(), lab()
                q("ifFalse", val(x[1]), "", other); block(x[2]); q("goto", r=end)
                q("label", r=other); block(x[3]); q("label", r=end)
    block(stmts)
    return out

def tac_line(quad):
    op, a, b, r = quad
    if op == "=": return f"{r} = {a}"
    if op == "neg": return f"{r} = -{a}"
    if op == "label": return f"{r}:"
    if op == "goto": return f"goto {r}"
    if op == "ifFalse": return f"ifFalse {a} goto {r}"
    if op in ("print", "param"): return f"{op} {a}"
    if op == "call": return f"{r} = call {a}, {b}"
    return f"{r} = {a} {op} {b}"

# ---------- PHASE 5: OPTIMIZER ----------
#  constant folding, constant propagation, algebraic simplification, dead code removal
def fold(n, env):
    k = n[0]
    if k == "var":
        if n[1] in env: return ("num", env[n[1]])
        if n[1] in CONST: return ("num", CONST[n[1]])
        return n
    if k == "neg":
        x = fold(n[1], env)
        return ("num", -x[1]) if x[0] == "num" else ("neg", x)
    if k == "bin":
        l, r = fold(n[2], env), fold(n[3], env)
        if l[0] == r[0] == "num":
            try: return ("num", binop(n[1], l[1], r[1]))
            except (ArithmeticError, ValueError): pass
        if n[1] in ("+", "-") and r == ("num", 0.0): return l
        if n[1] == "+" and l == ("num", 0.0): return r
        if n[1] in ("*", "/") and r == ("num", 1.0): return l
        if n[1] == "*" and l == ("num", 1.0): return r
        return ("bin", n[1], l, r, n[4])
    if k == "call":
        a = [fold(x, env) for x in n[2]]
        if all(x[0] == "num" for x in a):
            try: return ("num", float(FN[n[1]][2](*[x[1] for x in a])))
            except (ArithmeticError, ValueError): pass
        return ("call", n[1], a, n[3])
    return n

def assigned(items):
    names = set()
    for x in items:
        if x[0] == "set": names.add(x[1])
        elif x[0] == "if": names |= assigned(x[2]) | assigned(x[3])
        elif x[0] == "while": names |= assigned(x[2])
    return names

def optimize(items, env):
    out = []
    for x in items:
        k = x[0]
        if k == "set":
            v = fold(x[2], env); out.append(("set", x[1], v, x[3], x[4]))
            if v[0] == "num": env[x[1]] = v[1]
            else: env.pop(x[1], None)
        elif k == "print": out.append(("print", fold(x[1], env)))
        elif k == "if":
            c = fold(x[1], env)
            if c[0] == "num":                       # dead branch is removed
                out.extend(optimize(x[2] if c[1] else x[3], env))
            else:
                a, b = optimize(x[2], dict(env)), optimize(x[3], dict(env))
                for name in assigned(x[2]) | assigned(x[3]): env.pop(name, None)
                out.append(("if", c, a, b))
        else:
            if fold(x[1], env) == ("num", 0.0): continue          # loop never runs
            for name in assigned(x[2]): env.pop(name, None)
            out.append(("while", fold(x[1], env), optimize(x[2], dict(env))))
    return out

# ---------- PHASE 6: CODE GENERATOR ----------
def gen(stmts):
    code = []
    def g(n):
        k = n[0]
        if k == "num": code.append(("PUSH", n[1]))
        elif k == "var": code.append(("LOAD", n[1]))
        elif k == "neg": g(n[1]); code.append(("NEG",))
        elif k == "bin": g(n[2]); g(n[3]); code.append((OPN[n[1]],))
        elif k == "call":
            for a in n[2]: g(a)
            code.append(("CALL", n[1], len(n[2])))
    def jump(op): code.append((op, 0)); return len(code) - 1
    def patch(i): code[i] = (code[i][0], len(code))
    def block(items):
        for x in items:
            k = x[0]
            if k == "set":
                g(x[2]); code.append(("STORE", x[1]))
                if x[3]: code.extend([("LOAD", x[1]), ("PRINT",)])
            elif k == "print": g(x[1]); code.append(("PRINT",))
            elif k == "while":
                top = len(code); g(x[1]); out = jump("JZ"); block(x[2])
                code.append(("JMP", top)); patch(out)
            else:
                g(x[1]); other = jump("JZ"); block(x[2]); end = jump("JMP")
                patch(other); block(x[3]); patch(end)
    block(stmts)
    return code

def assembly(qs):
    """Register style target code made from the quadruples (shown for study)."""
    out = []
    jumps = {"<": "SETL", ">": "SETG", "<=": "SETLE", ">=": "SETGE", "==": "SETE", "!=": "SETNE"}
    for op, a, b, r in qs:
        if op == "label": out.append(f"{r}:")
        elif op == "goto": out.append(f"    JMP   {r}")
        elif op == "ifFalse": out += [f"    MOV   R1, {a}", "    CMP   R1, 0", f"    JE    {r}"]
        elif op == "=": out += [f"    MOV   R1, {a}", f"    MOV   [{r}], R1"]
        elif op == "neg": out += [f"    MOV   R1, {a}", "    NEG   R1", f"    MOV   [{r}], R1"]
        elif op == "print": out.append(f"    OUT   {a}")
        elif op == "param": out.append(f"    PUSH  {a}")
        elif op == "call": out += [f"    CALL  {a}", f"    MOV   [{r}], R0"]
        else:
            out += [f"    MOV   R1, {a}", f"    MOV   R2, {b}"]
            out += ["    CMP   R1, R2", f"    {jumps[op]:<5} R1"] if op in jumps else [f"    {OPN[op]:<5} R1, R2"]
            out.append(f"    MOV   [{r}], R1")
    return out

def ins_text(ins):
    return " ".join(fmt(a) if isinstance(a, float) else str(a) for a in ins)

# ---------- PHASE 7: VIRTUAL MACHINE ----------
LIMIT = 20000
def run(code, mem, trace=True):
    st, outs, steps, pc, count = [], [], [], 0, 0
    try:
        while pc < len(code):
            ins, here = code[pc], pc
            op = ins[0]; pc += 1; count += 1
            if count > LIMIT: raise Err(f"stopped after {LIMIT} steps - is the loop infinite?", phase="Runtime")
            if op == "PUSH": st.append(ins[1])
            elif op == "LOAD": st.append(mem[ins[1]] if ins[1] in mem else CONST[ins[1]])
            elif op == "STORE": mem[ins[1]] = st.pop()
            elif op == "NEG": st.append(-st.pop())
            elif op == "JMP": pc = ins[1]
            elif op == "JZ":
                if st.pop() == 0: pc = ins[1]
            elif op == "CALL":
                a = [st.pop() for _ in range(ins[2])][::-1]
                st.append(float(FN[ins[1]][2](*a)))
            elif op == "PRINT": v = st.pop(); outs.append(v); mem["ans"] = v
            else: b = st.pop(); a = st.pop(); st.append(binop(SYM[op], a, b))
            if trace: steps.append((here, list(st), len(outs), dict(mem)))
    except ZeroDivisionError: raise Err("division by zero", phase="Runtime")
    except (ValueError, OverflowError) as e: raise Err(f"math error: {e}", phase="Runtime")
    return outs, steps

STAGES = ["Lexer", "Parser", "Semantic", "Inter Code", "Optimizer", "CodeGen", "VM"]

def compile_run(src, mem, opt=True):
    t0 = time.perf_counter()
    R = dict(ok=[], err=None, fail=None, toks=[], tree=[], tree2=[], table={}, q0=[], q1=[],
             code=[], steps=[], res=[], mem=dict(mem), ms=0.0)
    cur = "Lexer"
    def done(nxt):
        nonlocal cur
        R["ok"].append(cur); cur = nxt
    try:
        R["toks"] = lex(src); done("Parser")
        R["tree"] = Parser(R["toks"]).program(); done("Semantic")
        R["table"] = analyze(R["tree"], mem); done("Inter Code")
        R["q0"] = quads(R["tree"]); done("Optimizer")
        env = {k: v for k, v in mem.items() if k != "ans"}
        R["tree2"] = optimize(R["tree"], env) if opt else R["tree"]
        R["q1"] = quads(R["tree2"]); done("CodeGen")
        R["code"] = gen(R["tree2"]); done("VM")
        R["res"], R["steps"] = run(R["code"], R["mem"]); done("")
    except Err as e:
        R["err"], R["fail"] = e, cur
    except RecursionError:
        R["err"], R["fail"] = Err("program is too deeply nested", phase=cur), cur
    R["ms"] = (time.perf_counter() - t0) * 1000
    return R

# ---------- GRAMMAR, FIRST and FOLLOW sets (computed, not typed by hand) ----------
GRAMMAR = """
program  -> stmts
stmts    -> ; stmts | compound stmts | simple tail | ε
tail     -> ; stmts | ε
compound -> ifstmt | while ( cond ) block
ifstmt   -> if ( cond ) block elsepart
elsepart -> else other | ε
other    -> block | ifstmt
block    -> { stmts }
simple   -> print cond | ID = cond | cond
cond     -> expr compare
compare  -> RELOP expr | ε
expr     -> term expr'
expr'    -> + term expr' | - term expr' | ε
term     -> unary term'
term'    -> * unary term' | / unary term' | % unary term' | ε
unary    -> - unary | + unary | power
power    -> primary exponent
exponent -> ^ unary | ε
primary  -> NUM | ID call | ( cond )
call     -> ( args ) | ε
args     -> cond more | ε
more     -> , cond more | ε
"""

def first_follow():
    rules = {}
    for line in GRAMMAR.strip().split("\n"):
        head, body = line.split("->")
        rules[head.strip()] = [alt.split() for alt in body.split(" | ")]
    first, follow = {n: set() for n in rules}, {n: set() for n in rules}
    follow["program"].add("$")
    def of(seq):
        res = set()
        for x in seq:
            f = first[x] if x in rules else {x}
            res |= f - {"ε"}
            if "ε" not in f: return res
        return res | {"ε"}
    for _ in range(20):
        for n, alts in rules.items():
            for a in alts: first[n] |= of(a)
        for n, alts in rules.items():
            for a in alts:
                for i, x in enumerate(a):
                    if x in rules:
                        rest = of(a[i + 1:])
                        follow[x] |= rest - {"ε"}
                        if "ε" in rest: follow[x] |= follow[n]
    return [(n, "  ".join(sorted(first[n])), "  ".join(sorted(follow[n]))) for n in rules]

# =====================================================================
#  GUI
# =====================================================================
BG, CARD, CARD2, INP = "#070817", "#11132b", "#1c1f45", "#0a0b1c"
TXT, MUT, LINE = "#eef0ff", "#8b91bd", "#2c3162"
ACC, PINK, CY, OK, ERR, WARN = "#7c5cff", "#ff4fd8", "#22d3ee", "#34f5a4", "#ff5c7a", "#ffc83d"
KCOL = {"num": CY, "var": OK, "neg": PINK, "bin": "#a78bfa", "call": WARN, "set": PINK,
        "print": OK, "if": WARN, "while": WARN, "block": "#8b91bd"}
TOKNAME = {"+": "PLUS", "-": "MINUS", "*": "MULTIPLY", "/": "DIVIDE", "%": "MODULO", "^": "POWER",
           "(": "LPAREN", ")": "RPAREN", ",": "COMMA", "=": "ASSIGN", ";": "SEMICOLON",
           "num": "NUMBER", "id": "IDENTIFIER", "end": "EOF", "<": "LESS", ">": "GREATER",
           "<=": "LESS_EQ", ">=": "GREATER_EQ", "==": "EQUAL", "!=": "NOT_EQUAL", "{": "LBRACE",
           "}": "RBRACE", "if": "KEYWORD", "else": "KEYWORD", "while": "KEYWORD", "print": "KEYWORD"}
EX = {
    "Basic": "2 + 3 * 4 - (10 / 4) ^ 2",
    "Variables": "x = 5;\ny = x * 2 + 1;\ny ^ 2",
    "Functions": "r = 3;\nsqrt(pi * r ^ 2) + max(4, 9, 2)",
    "If Else": "marks = 8;\nif (marks >= 5) {\n  print marks * 10;\n} else {\n  print 0;\n}",
    "While Loop": "i = 1; sum = 0;\nwhile (i <= 5) {\n  sum = sum + i;\n  i = i + 1;\n}\nprint sum",
    "Optimizer": "a = 10;\nb = a * 1 + 0;\nif (2 > 3) { print 99; }\nb * (2 + 3) ^ 2",
    "Error": "x = 5;\ny = x + * 3",
}

def rgb(h): return [int(h[i:i + 2], 16) for i in (1, 3, 5)]
def mix(a, b, t): return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))

def rrect(c, x1, y1, x2, y2, r, **kw):
    p = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
         x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(p, smooth=True, **kw)

class Btn(tk.Canvas):
    def __init__(s, p, text, cmd, color, w=64, h=42, size=11, bg=CARD):
        super().__init__(p, width=w, height=h, bg=bg, highlightthickness=0, cursor="hand2")
        s.cmd, s.color = cmd, color
        s.sh = rrect(s, 2, 2, w - 2, h - 2, 14, fill=mix(CARD2, color, .18), outline=mix(CARD2, color, .6), width=1)
        s.tx = s.create_text(w / 2, h / 2, text=text, fill=TXT, font=("Segoe UI", size, "bold"))
        s.bind("<Enter>", lambda e: s.paint(.85, color))
        s.bind("<Leave>", lambda e: s.paint(.18, mix(CARD2, color, .6)))
        s.bind("<Button-1>", lambda e: s.paint(1, "#ffffff"))
        s.bind("<ButtonRelease-1>", s.up)
    def paint(s, t, outline):
        s.itemconfig(s.sh, fill=mix(CARD2, s.color, t), outline=outline)
        s.itemconfig(s.tx, fill=INP if t > .5 else TXT)
    def up(s, e):
        s.paint(.85, s.color)
        if 0 <= e.x <= s.winfo_width() and 0 <= e.y <= s.winfo_height(): s.cmd()

class Header(tk.Canvas):
    """Animated 'constellation' banner."""
    def __init__(s, p):
        super().__init__(p, height=70, bg=BG, highlightthickness=0)
        s.dots = [[random.uniform(0, 1400), random.uniform(0, 70),
                   random.uniform(-.6, .6), random.uniform(-.3, .3)] for _ in range(55)]
        s.tick = 0
        s.animate()
    def animate(s):
        s.delete("all"); w = max(s.winfo_width(), 900); s.tick += 1
        for d in s.dots:
            d[0] = (d[0] + d[2]) % w; d[1] = (d[1] + d[3]) % 70
        for i, a in enumerate(s.dots):
            for b in s.dots[i + 1:]:
                dist = math.hypot(a[0] - b[0], a[1] - b[1])
                if dist < 80: s.create_line(a[0], a[1], b[0], b[1], fill=mix(ACC, BG, dist / 80))
            s.create_oval(a[0] - 1.5, a[1] - 1.5, a[0] + 1.5, a[1] + 1.5, fill=CY, outline="")
        glow = (math.sin(s.tick / 12) + 1) / 2
        for r in (31, 27): s.create_oval(48 - r, 35 - r, 48 + r, 35 + r, outline=mix(BG, PINK, glow * (36 - r) / 9), width=2)
        s.create_oval(26, 13, 70, 57, fill=ACC, outline=CY, width=2)
        s.create_text(48, 34, text="∑", fill="white", font=("Segoe UI", 20, "bold"))
        s.create_text(92, 26, anchor="w", text="SMART CALCULATOR COMPILER", fill="white", font=("Segoe UI", 18, "bold"))
        s.create_text(93, 53, anchor="w", text="See every compiler phase come alive", fill=mix(CY, PINK, glow), font=("Segoe UI", 10))
        s.create_text(w - 24, 35, anchor="e", text="COMPILER CONSTRUCTION", fill=CY, font=("Segoe UI", 11, "bold"))
        s.after(40, s.animate)

class Pipeline(tk.Canvas):
    def __init__(s, p):
        super().__init__(p, height=88, bg=BG, highlightthickness=0)
        s.state = {n: "idle" for n in STAGES}; s.run_id = 0
        s.bind("<Configure>", lambda e: s.draw())
    def draw(s):
        s.delete("all"); w = max(s.winfo_width(), 600); step = w / len(STAGES)
        for i, n in enumerate(STAGES):
            x = i * step + step / 2
            col = {"idle": LINE, "ok": OK, "fail": ERR}[s.state[n]]
            if i < len(STAGES) - 1: s.create_line(x + 46, 36, x + step - 46, 36, fill=col, width=3, arrow="last")
            if s.state[n] != "idle": rrect(s, x - 47, 11, x + 47, 61, 18, fill="", outline=mix(BG, col, .35), width=4)
            rrect(s, x - 43, 16, x + 43, 56, 16, fill=mix(CARD, col, .2), outline=col, width=2)
            s.create_text(x, 36, text=n, fill=TXT if s.state[n] != "idle" else MUT, font=("Segoe UI", 9, "bold"))
            s.create_text(x, 76, text=f"PHASE {i + 1}", fill=MUT, font=("Segoe UI", 8))
    def play(s, ok, fail):
        s.run_id += 1; rid = s.run_id
        s.state = {n: "idle" for n in STAGES}; s.draw()
        for i, (n, v) in enumerate([(n, "ok") for n in ok] + ([(fail, "fail")] if fail else [])):
            s.after(140 * (i + 1), lambda n=n, v=v: s.mark(n, v, rid))
    def mark(s, n, v, rid):
        if rid == s.run_id: s.state[n] = v; s.draw()

def scrolled(p, widget_class, **kw):
    f = tk.Frame(p, bg=INP)
    w = widget_class(f, **kw)
    sb = ttk.Scrollbar(f, command=w.yview); w.config(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y"); w.pack(fill="both", expand=True)
    return f, w

def textbox(p):
    f, t = scrolled(p, tk.Text, bg=INP, fg=TXT, relief="flat", padx=16, pady=12, wrap="word", height=5, width=20,
                    font=("Consolas", 12), highlightthickness=0, state="disabled")
    t.tag_config("v", foreground=OK, font=("Consolas", 20, "bold"))
    t.tag_config("e", foreground=ERR, font=("Consolas", 12, "bold"))
    t.tag_config("m", foreground=MUT)
    t.tag_config("h", foreground=CY, font=("Segoe UI", 14, "bold"))
    return f, t

def put(t, segs, clear=True):
    t.config(state="normal")
    if clear: t.delete("1.0", "end")
    for text, tag in segs: t.insert("end", text, tag)
    t.config(state="disabled"); t.see("1.0" if clear else "end")

def table(p, cols):
    f, tv = scrolled(p, ttk.Treeview, columns=cols, show="headings", height=4)
    for c in cols: tv.heading(c, text=c); tv.column(c, width=100, anchor="center")
    return f, tv

def fill(tv, rows):
    tv.delete(*tv.get_children())
    for r in rows: tv.insert("", "end", values=r)

class App(tk.Tk):
    def __init__(s):
        super().__init__()
        s.title("Smart Calculator Compiler"); s.configure(bg=BG)
        w, h = min(1320, s.winfo_screenwidth() - 20), min(800, s.winfo_screenheight() - 80)
        s.geometry(f"{w}x{h}+0+0"); s.minsize(1000, 600)
        try: s.state("zoomed")          # open maximized on Windows
        except tk.TclError: pass
        s.mem, s.hist, s.hi, s.last = {}, [], 0, None
        s.opt = tk.BooleanVar(value=True)
        s.steps, s.code, s.outs, s.pos, s.job, s.tree_job = [], [], [], 0, None, []
        s.style()
        Header(s).pack(fill="x")
        s.status = tk.Label(s, text="Ready  -  write a program and press F5 (or Ctrl+Enter)", anchor="w",
                            bg=CARD, fg=MUT, padx=18, pady=7, font=("Segoe UI", 10))
        s.status.pack(fill="x", side="bottom")
        body = tk.Frame(s, bg=BG); body.pack(fill="both", expand=True, padx=12, pady=6)
        s.left(body); s.right(body)
        put(s.tape, [("Welcome!\n\n", "h"), ("Press an example button, or write a program and press F5.\n", "m"),
                     ("Then open 'Live VM' and press Play, or try the 'Graph' tab.\n\n", "m")])
        s.bind("<F5>", lambda e: s.go())
        s.ent.focus_set()

    def style(s):
        st = ttk.Style(s); st.theme_use("clam")
        st.configure("TNotebook", background=BG, borderwidth=0, bordercolor=BG, lightcolor=BG, darkcolor=BG)
        st.configure("TNotebook.Tab", background=CARD, foreground=MUT, padding=(7, 6), borderwidth=0,
                     font=("Segoe UI", 9, "bold"))
        st.map("TNotebook.Tab", background=[("selected", ACC)], foreground=[("selected", "white")])
        st.configure("Treeview", background=INP, fieldbackground=INP, foreground=TXT, rowheight=30,
                     borderwidth=0, font=("Consolas", 11))
        st.configure("Treeview.Heading", background=CARD2, foreground=CY, relief="flat", font=("Segoe UI", 10, "bold"))
        st.map("Treeview", background=[("selected", ACC)])
        st.configure("Vertical.TScrollbar", background=CARD2, troughcolor=INP, bordercolor=INP, arrowcolor=MUT)

    # ---------- left: calculator ----------
    def left(s, body):
        L = tk.Frame(body, bg=CARD, padx=12, pady=8, highlightbackground=LINE, highlightthickness=1)
        L.pack(side="left", fill="y")
        d = tk.Frame(L, bg=INP, padx=10, pady=2, highlightbackground=ACC, highlightthickness=2); d.pack(fill="x")
        s.sub = tk.Label(d, text="Ready", bg=INP, fg=MUT, anchor="e", font=("Consolas", 10)); s.sub.pack(fill="x")
        s.big = tk.Label(d, text="0", bg=INP, fg=CY, anchor="e", width=13, font=("Consolas", 24, "bold")); s.big.pack(fill="x")
        s.ent = tk.Text(L, width=30, height=6, bg=INP, fg=TXT, insertbackground=CY, relief="flat",
                        font=("Consolas", 11), padx=8, pady=4, undo=True, wrap="none",
                        highlightthickness=2, highlightbackground=LINE, highlightcolor=CY)
        s.ent.pack(fill="x", pady=6)
        s.ent.tag_config("bad", background="#5a1d33")
        s.ent.bind("<Control-Return>", lambda e: s.go() or "break")
        row = tk.Frame(L, bg=CARD); row.pack(fill="x")
        Btn(row, "▶ RUN (F5)", s.go, PINK, w=112, h=32, size=10).pack(side="left")
        Btn(row, "Open", s.open_file, CY, w=56, h=32, size=9).pack(side="left", padx=2)
        Btn(row, "Save", s.save_file, CY, w=52, h=32, size=9).pack(side="left")
        tk.Checkbutton(row, text="Optimizer", variable=s.opt, bg=CARD, fg=TXT, selectcolor=INP,
                       activebackground=CARD, activeforeground=TXT, highlightthickness=0).pack(side="left", padx=2)
        P = tk.Frame(L, bg=CARD); P.pack(pady=6)
        keys = ["sin(", "cos(", "sqrt(", "⌫", "C", "log(", "fact(", "pi", "ans", "^",
                "7", "8", "9", "/", "(", "4", "5", "6", "*", ")", "1", "2", "3", "-", "%",
                "0", ".", ",", "+", "="]
        for i, k in enumerate(keys):
            col = ERR if k == "C" else PINK if k == "=" else CY if k[0].isalpha() else ACC if not k.isdigit() else "#4b52a8"
            Btn(P, k, lambda k=k: s.press(k), col, w=60, h=27, size=9).grid(row=i // 5, column=i % 5, padx=2, pady=1)
        tk.Label(L, text="TRY AN EXAMPLE", bg=CARD, fg=MUT, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        ex = tk.Frame(L, bg=CARD); ex.pack(fill="x", pady=2)
        for i, (n, v) in enumerate(EX.items()):
            Btn(ex, n, lambda v=v: s.load(v), CY if n != "Error" else ERR, w=77, h=25, size=8).grid(row=i // 4, column=i % 4, padx=1, pady=2)

    # ---------- right: phases ----------
    def right(s, body):
        R = tk.Frame(body, bg=BG); R.pack(side="left", fill="both", expand=True, padx=(14, 0))
        Btn(R, "💾  Save report", s.save, CY, w=170, h=30, size=9, bg=BG).pack(side="bottom", anchor="e", pady=(4, 0))
        s.pipe = Pipeline(R); s.pipe.pack(fill="x")
        s.nb = nb = ttk.Notebook(R); nb.pack(fill="both", expand=True, pady=(6, 0))

        f, s.tape = textbox(nb); nb.add(f, text="Result")
        f, s.tok = table(nb, ("#", "Token type", "Lexeme", "Line", "Column")); nb.add(f, text="Tokens")

        f, gram = textbox(nb); nb.add(f, text="Grammar")
        sets = first_follow()
        put(gram, [("CONTEXT FREE GRAMMAR\n", "h"), (GRAMMAR, ""), ("\nFIRST SETS\n", "h")]
                  + [(f"FIRST({n}) = {{ {a} }}\n", "") for n, a, _ in sets]
                  + [("\nFOLLOW SETS\n", "h")]
                  + [(f"FOLLOW({n}) = {{ {b} }}\n", "") for n, _, b in sets]
                  + [("\nNote: 'ID = ...' and an expression both can start with ID, so the parser\n"
                      "looks 2 tokens ahead there. Everywhere else 1 token is enough.\n", "m")])

        f, s.vars = table(nb, ("Name", "Type", "First line", "Assigned", "Used", "Value")); nb.add(f, text="Symbols")

        f = tk.Frame(nb, bg=INP); nb.add(f, text="AST")
        s.ast = tk.Canvas(f, bg=INP, highlightthickness=0)
        vs = ttk.Scrollbar(f, command=s.ast.yview); vs.pack(side="right", fill="y")
        hs = ttk.Scrollbar(f, orient="horizontal", command=s.ast.xview); hs.pack(side="bottom", fill="x")
        s.ast.config(yscrollcommand=vs.set, xscrollcommand=hs.set); s.ast.pack(fill="both", expand=True)

        f, s.inter = table(nb, ("Line", "Before optimization", "After optimization")); nb.add(f, text="TAC")
        f, s.quad = table(nb, ("#", "Operator", "Arg 1", "Arg 2", "Result")); nb.add(f, text="Quads")
        f, s.asm = textbox(nb); nb.add(f, text="Assembly")
        f, s.byte = table(nb, ("Address", "Bytecode")); nb.add(f, text="Bytecode")

        s.vmtab = f = tk.Frame(nb, bg=INP); nb.add(f, text="Live VM")
        bar = tk.Frame(f, bg=INP); bar.pack(fill="x", pady=8, padx=10)
        for text, cmd, col in (("▶ Play", s.play, OK), ("⏸ Pause", s.pause, WARN),
                               ("Step ▸", s.step, CY), ("⟲ Reset", s.reset, PINK)):
            Btn(bar, text, cmd, col, w=100, h=36, size=10, bg=INP).pack(side="left", padx=3)
        s.vm = tk.Canvas(f, bg=INP, highlightthickness=0); s.vm.pack(fill="both", expand=True)
        s.vm.bind("<Configure>", lambda e: s.draw_vm())

        f = tk.Frame(nb, bg=INP); nb.add(f, text="Graph")
        bar = tk.Frame(f, bg=INP); bar.pack(fill="x", pady=8, padx=10)
        tk.Label(bar, text="y =", bg=INP, fg=CY, font=("Consolas", 15, "bold")).pack(side="left")
        s.fx = tk.Entry(bar, bg=CARD2, fg=TXT, insertbackground=CY, relief="flat", font=("Consolas", 14), width=28)
        s.fx.insert(0, "sin(x) * x"); s.fx.pack(side="left", padx=8, ipady=5)
        s.fx.bind("<Return>", lambda e: s.plot())
        Btn(bar, "Plot", s.plot, PINK, w=90, h=36, bg=INP).pack(side="left")
        s.gr = tk.Canvas(f, bg=INP, highlightthickness=0); s.gr.pack(fill="both", expand=True)
        s.gr.bind("<Configure>", lambda e: s.plot())


    # ---------- actions ----------
    def source(s): return s.ent.get("1.0", "end-1c")

    def set_source(s, text):
        s.ent.delete("1.0", "end"); s.ent.insert("1.0", text)

    def press(s, k):
        if k == "C": s.set_source("")
        elif k == "⌫": s.ent.delete("insert-1c")
        elif k == "=": s.go()
        else: s.ent.insert("insert", k)
        s.ent.focus_set()

    def load(s, v):
        s.mem = {}                      # every example starts fresh
        s.set_source(v); s.go()

    def open_file(s):
        path = filedialog.askopenfilename(filetypes=[("Program", "*.calc *.txt"), ("All files", "*.*")])
        if not path: return
        try:
            with open(path, encoding="utf-8") as f: s.set_source(f.read())
        except (OSError, UnicodeError) as e: messagebox.showerror("Open", str(e))

    def save_file(s):
        path = filedialog.asksaveasfilename(defaultextension=".calc", filetypes=[("Program", "*.calc *.txt")])
        if not path: return
        with open(path, "w", encoding="utf-8") as f: f.write(s.source())
        s.status.config(text=f"Program saved: {path}", fg=OK)

    def go(s):
        raw = s.source()
        if not raw.strip(): return
        s.ent.tag_remove("bad", "1.0", "end")
        R = compile_run(raw, s.mem, s.opt.get()); s.last = (raw, R)
        s.pipe.play(R["ok"], R["fail"])
        oneline = " ".join(raw.split())
        if R["err"]:
            e = R["err"]
            where = "" if e.phase == "Runtime" else f" at line {e.line}, column {e.col}"
            put(s.tape, [(f"✖ {e.phase} error{where}: {e.msg}\n\n", "e")], False)
            if where: s.ent.tag_add("bad", f"{e.line}.0", f"{e.line}.end+1c")
            s.big.config(text="Error", fg=ERR); s.sub.config(text=e.msg[:36])
            s.status.config(text=f"✖ {e.phase} error{where}: {e.msg}", fg=ERR)
        else:
            s.mem = R["mem"]
            put(s.tape, [(raw + "\n", "m")] + [(f"= {fmt(v)}\n", "v") for v in R["res"][-200:]] + [("\n", "m")], False)
            s.sub.config(text=oneline[-36:])
            if R["res"]: s.count_up(R["res"][-1])
            else: s.big.config(text="done", fg=CY)
            s.status.config(text=f"✔ Compiled and executed in {R['ms']:.2f} ms  ·  {len(R['toks']) - 1} tokens  ·  "
                                 f"intermediate code {len(R['q0'])} → {len(R['q1'])} instructions", fg=OK)
        fill(s.tok, [(i + 1, TOKNAME[t[0]], fmt(t[1]) if t[0] == "num" else t[1] or "∅", t[2], t[3])
                     for i, t in enumerate(R["toks"])])
        a, b = [tac_line(q) for q in R["q0"]], [tac_line(q) for q in R["q1"]]
        fill(s.inter, [(i + 1, a[i] if i < len(a) else "", b[i] if i < len(b) else "")
                       for i in range(max(len(a), len(b)))])
        fill(s.quad, [(i + 1,) + q for i, q in enumerate(R["q1"])])
        put(s.asm, [("\n".join(assembly(R["q1"])), "")])
        fill(s.byte, [(f"{i:03d}", ins_text(c)) for i, c in enumerate(R["code"])])
        rows = [(n, "number", d["line"], d["set"], d["used"], fmt(s.mem[n]) if n in s.mem else "-")
                for n, d in R["table"].items()]
        fill(s.vars, rows + [(k, "constant", "built-in", "-", "-", fmt(v)) for k, v in CONST.items()])
        s.pause(); s.steps, s.code, s.outs, s.pos = R["steps"], R["code"], R["res"], 0; s.draw_vm()
        s.draw_ast(R)

    def count_up(s, target, i=1, run_id=None):
        """Result display rolls up to the answer."""
        if run_id is None: run_id = s.pipe.run_id
        if run_id != s.pipe.run_id: return
        text = fmt(target if i >= 14 or abs(target) > 1e12 else target * (1 - (1 - i / 14) ** 3))
        s.big.config(text=text, fg=CY, font=("Consolas", 24 if len(text) <= 12 else 16, "bold"))
        if i < 14 and abs(target) <= 1e12: s.after(25, s.count_up, target, i + 1, run_id)

    # ---------- animated AST ----------
    def draw_ast(s, R):
        for j in s.tree_job: s.after_cancel(j)
        s.tree_job = []; cv = s.ast; cv.delete("all"); cv.xview_moveto(0); cv.yview_moveto(0)
        if not R["tree"]:
            cv.create_text(30, 30, anchor="nw", text="No tree - fix the error first", fill=MUT, font=("Segoe UI", 12))
            return
        y, right, delay = 20, 0, 0
        step = 45 if len(R["toks"]) < 60 else 3
        for title, trees in (("BEFORE optimization", R["tree"]), ("AFTER optimization", R["tree2"])):
            cv.create_text(24, y, anchor="nw", text=title, fill=CY, font=("Segoe UI", 12, "bold")); y += 50
            for tree in trees:
                nodes, links, leaf = [], [], [0]
                def place(n, depth):
                    ks = [place(c, depth + 1) for c in kids(n)]
                    if ks: x = (ks[0][0] + ks[-1][0]) / 2
                    else: x = 70 + leaf[0] * 100; leaf[0] += 1
                    me = (x, y + depth * 76, n)
                    nodes.append(me); links.extend((me, k) for k in ks)
                    return me
                place(tree, 0)
                for a, b in links: cv.create_line(a[0], a[1], b[0], b[1], fill=LINE, width=3)
                for x, ny, n in sorted(nodes, key=lambda m: m[1]):
                    delay += step
                    s.tree_job.append(s.after(delay, s.node, x, ny, label(n), KCOL[n[0]]))
                y = max(m[1] for m in nodes) + 80
                right = max(right, leaf[0] * 100 + 100)
        cv.config(scrollregion=(0, 0, right, y))

    def node(s, x, y, text, col):
        w = max(24, len(text) * 5 + 12)
        rrect(s.ast, x - w - 3, y - 25, x + w + 3, y + 25, 24, fill="", outline=mix(INP, col, .3), width=3)
        rrect(s.ast, x - w, y - 22, x + w, y + 22, 22, fill=mix(INP, col, .18), outline=col, width=2)
        s.ast.create_text(x, y, text=text, fill=TXT, font=("Consolas", 12, "bold"))

    # ---------- live virtual machine ----------
    def draw_vm(s):
        cv = s.vm; cv.delete("all"); h = max(cv.winfo_height(), 220); w = max(cv.winfo_width(), 600)
        if not s.steps:
            cv.create_text(w / 2, h / 2, text="Run a program first, then press Play", fill=MUT, font=("Segoe UI", 13))
            return
        cv.create_text(30, 14, anchor="w", text="INSTRUCTIONS", fill=CY, font=("Segoe UI", 11, "bold"))
        rows = max(3, int((h - 60) / 26)); cur = s.pos - 1
        pc = s.steps[cur][0] if cur >= 0 else -1
        first = max(0, min(pc - rows // 2, len(s.code) - rows))
        for row, i in enumerate(range(first, min(first + rows, len(s.code)))):
            y = 42 + row * 26
            if i == pc: rrect(cv, 16, y - 12, 210, y + 12, 10, fill=ACC, outline=CY)
            cv.create_text(28, y, anchor="w", text=f"{i:03d}   {ins_text(s.code[i])}", font=("Consolas", 11),
                           fill=TXT if i == pc else MUT)
        stack, count, memory = s.steps[cur][1:] if cur >= 0 else ([], 0, {})
        out = s.outs[:count]
        if s.pos == 0:
            cv.create_text(220 + (w - 220) / 2, h / 2, text="Press  ▶ Play  to watch the program run",
                           fill=CY, font=("Segoe UI", 13, "bold"))
        mid = 220 + (w - 220) * .28
        cv.create_text(mid, 14, text="STACK", fill=PINK, font=("Segoe UI", 11, "bold"))
        size = min(42, (h - 90) / max(len(stack), 1))
        for i, v in enumerate(stack):
            y = h - 40 - i * size
            col = WARN if i == len(stack) - 1 else ACC
            rrect(cv, mid - 85, y - size + 4, mid + 85, y, 8, fill=mix(INP, col, .35), outline=col, width=2)
            cv.create_text(mid, y - size / 2 + 2, text=fmt(v), fill=TXT, font=("Consolas", 12, "bold"))
        cv.create_line(mid - 100, h - 32, mid + 100, h - 32, fill=PINK, width=4)
        ox = 220 + (w - 220) * .84
        cv.create_text(ox, 14, text="OUTPUT", fill=OK, font=("Segoe UI", 11, "bold"))
        for i, v in enumerate(out[-8:]):
            cv.create_text(ox, 50 + i * 34, text=fmt(v), fill=OK, font=("Consolas", 18, "bold"))
        mx = 220 + (w - 220) * .6
        cv.create_text(mx, 14, text="MEMORY", fill=WARN, font=("Segoe UI", 11, "bold"))
        for i, (name, v) in enumerate(list(memory.items())[:10]):
            cv.create_text(mx, 46 + i * 28, text=f"{name} = {fmt(v)}", fill=TXT, font=("Consolas", 12))
        cv.create_text(mid, h - 6, anchor="s", text=f"step {s.pos} / {len(s.steps)}", fill=MUT, font=("Segoe UI", 8))
        if s.pos == len(s.steps):
            cv.create_text(ox, h - 50, text="✔ Program finished", fill=OK, font=("Segoe UI", 12, "bold"))

    def step(s):
        if s.pos < len(s.steps): s.pos += 1; s.draw_vm()

    def pause(s):
        if s.job: s.after_cancel(s.job); s.job = None

    def reset(s):
        s.pause(); s.pos = 0; s.draw_vm()

    def play(s):
        s.pause()
        if s.pos >= len(s.steps): s.pos = 0
        def tick():
            s.step()
            s.job = s.after(550, tick) if s.pos < len(s.steps) else None
        tick()

    # ---------- graph plotter (reuses the compiler) ----------
    def plot(s):
        cv = s.gr; cv.delete("all")
        w, h = max(cv.winfo_width(), 200), max(cv.winfo_height(), 150)
        try:
            tree = Parser(lex(s.fx.get())).program()
            if len(tree) != 1 or tree[0][0] != "print": raise Err("type one expression using x")
            analyze(tree, set(s.mem) | {"x"})
            env = {k: v for k, v in s.mem.items() if k != "x"}
            code = gen(optimize(tree, env))
        except (Err, RecursionError) as e:
            cv.create_text(w / 2, h / 2, text=f"✖ {getattr(e, 'msg', 'too complex')}", fill=ERR, font=("Segoe UI", 13))
            return
        pts = []
        for i in range(401):
            x = -10 + i * .05
            try:
                y = run(code, dict(s.mem, x=x), False)[0][0]
                pts.append((x, y if math.isfinite(y) and abs(y) < 1e6 else None))
            except Err: pts.append((x, None))
        ys = [abs(y) for _, y in pts if y is not None]
        top = min(max(ys, default=1) * 1.1, 50) or 1
        px = lambda x: 30 + (x + 10) / 20 * (w - 60)
        py = lambda y: h / 2 - y / top * (h / 2 - 34)
        for i in range(-10, 11, 2):
            cv.create_line(px(i), 20, px(i), h - 20, fill=CARD2)
            cv.create_text(px(i), h / 2 + 14, text=str(i), fill=TXT, font=("Consolas", 9, "bold"), tags="num")
        for k in (-1, -.5, .5, 1):
            cv.create_line(30, py(k * top), w - 30, py(k * top), fill=CARD2)
            cv.create_text(px(0) + 6, py(k * top), anchor="w", text=f"{k * top:.3g}", fill=MUT, font=("Consolas", 9))
        cv.create_line(30, h / 2, w - 30, h / 2, fill=MUT); cv.create_line(w / 2, 20, w / 2, h - 20, fill=MUT)
        prev = None
        for x, y in pts:
            cur = None if y is None or abs(y) > top * 1.2 else (px(x), py(y))
            if prev and cur:
                col = mix(CY, PINK, (x + 10) / 20)
                cv.create_line(*prev, *cur, fill=mix(INP, col, .3), width=8, capstyle="round")
                cv.create_line(*prev, *cur, fill=col, width=3, capstyle="round")
            prev = cur
        cv.tag_raise("num")          # numbers stay on top of the curve

    def save(s):
        if not s.last: messagebox.showinfo("Save report", "Run a calculation first."); return
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="compiler_report.txt")
        if not path: return
        raw, R = s.last
        parts = [("SOURCE PROGRAM", [raw]),
                 ("1. TOKENS", [f"{TOKNAME[t[0]]:<12}{t[1]}" for t in R["toks"]]),
                 ("2. SYMBOL TABLE", [f"{n:<10}line {d['line']}  assigned {d['set']}  used {d['used']}" for n, d in R["table"].items()]),
                 ("3. INTERMEDIATE CODE", [tac_line(q) for q in R["q0"]]),
                 ("4. OPTIMIZED CODE", [tac_line(q) for q in R["q1"]]),
                 ("5. ASSEMBLY", assembly(R["q1"])),
                 ("6. BYTECODE", [ins_text(c) for c in R["code"]]),
                 ("RESULT", [f"{R['err'].phase} error: {R['err'].msg}"] if R["err"] else [fmt(v) for v in R["res"]])]
        with open(path, "w", encoding="utf-8") as f:
            for title, lines in parts:
                f.write(f"{title}\n{'-' * 30}\n" + "\n".join(lines) + "\n\n")
        s.status.config(text=f"Report saved: {path}", fg=OK)

if __name__ == "__main__":
    App().mainloop()