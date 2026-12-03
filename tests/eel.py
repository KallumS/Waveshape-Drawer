"""EEL2 and JSFX, enough to run EQ Drawer outside REAPER.

REAPER compiles a JSFX's EEL2 to machine code; nothing outside REAPER runs
it but ysfx (which this container may not build). This file is a small,
strict stand-in: a parser that follows WDL's own grammar (eel2/eel2.y) and
a compiler to Python closures that follows WDL's semantics where they
surprise:

  - precedence, highest first: unary (- + !), ^, % << >>, /, *, -, +,
    & | ~, comparisons, && ||, ?: ; assignment takes a whole ?: on its right
    (so `a*b%c` is `a*(b%c)`, and `-x^2` is `(-x)^2`, as in REAPER);
  - == and != compare within 0.00001 (NSEEL_CLOSEFACTOR); === and !== exactly;
  - a value is true when |x| >= 0.00001;
  - % takes absolute integer values and gives 0 for % 0;
  - & | ~ << >> work on 64-bit integers;
  - memory is indexed by (unsigned)(x + 0.00001); outside it reads 0;
  - a function's parameters and locals are its own storage, kept between
    calls (EEL2 has no stack; no recursion);
  - imported files' @init runs before the main file's.

Anything the scripts use that this does not know raises, so a typo or an
unsupported construct fails a test instead of passing quietly.
"""

import math
import os
import re
import struct
from array import array

import numpy as np

CLOSE = 0.00001


class EelError(Exception):
    pass


# --------------------------------------------------------------------------
# Lexer

TOKEN_RE = re.compile(r"""
    (?P<ws>\s+|//[^\n]*|/\*.*?\*/)
  | (?P<hex>0x[0-9A-Fa-f]+)
  | (?P<num>(\d+\.?\d*|\.\d+)(?![eE][-+]?\d))
  | (?P<dollar>\$(pi|e|phi|x[0-9A-Fa-f]+|'[^']'))
  | (?P<char>'[^'\n]{1,4}')
  | (?P<str>"(\\.|[^"\\])*")
  | (?P<ident>\#?[A-Za-z_][A-Za-z_0-9.]*|\#)
  | (?P<op>===|!==|<<|>>|==|!=|<=|>=|&&|\|\||\+=|-=|\*=|/=|%=|\^=|\|=|&=|~=|[-+*/%^&|~!<>=?:;,()\[\]])
""", re.S | re.X)


def lex(src, name="?"):
    toks = []
    pos = 0
    line = 1
    while pos < len(src):
        m = TOKEN_RE.match(src, pos)
        if not m:
            raise EelError(f"{name}:{line}: cannot read {src[pos:pos+20]!r}")
        kind = m.lastgroup
        text = m.group(kind)
        if kind != "ws":
            toks.append((kind, text, line))
        line += text.count("\n")
        pos = m.end()
    toks.append(("eof", "", line))
    return toks


def char_value(s):
    v = 0
    for ch in s:
        v = v * 256 + ord(ch)
    return float(v)


def unescape(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            n = s[i + 1]
            out.append({"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}.get(n, n))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


# --------------------------------------------------------------------------
# Parser: produces tuples ("kind", ...)

class Parser:
    def __init__(self, toks, name):
        self.t = toks
        self.i = 0
        self.name = name

    def peek(self, k=0):
        return self.t[self.i + k]

    def err(self, msg):
        k, text, line = self.peek()
        raise EelError(f"{self.name}:{line}: {msg} (at {text!r})")

    def take(self, text=None):
        tok = self.t[self.i]
        if text is not None and tok[1] != text:
            self.err(f"expected {text!r}")
        self.i += 1
        return tok

    def at(self, text):
        return self.t[self.i][1] == text and self.t[self.i][0] in ("op",)

    # program / expression: sequence separated by ;
    def program(self, stop=("eof",)):
        items = []
        while True:
            k, text, _ = self.peek()
            if k == "eof" or (k == "op" and text in stop):
                break
            if k == "op" and text == ";":
                self.take()
                continue
            if k == "ident" and text == "function":
                items.append(self.function())
                continue
            items.append(self.ifelse())
            if self.at(";"):
                self.take()
            elif not (self.peek()[0] == "eof" or (self.peek()[0] == "op" and self.peek()[1] in stop)):
                self.err("expected ;")
        return ("seq", items)

    def function(self):
        self.take("function")
        k, name, line = self.take()
        if k != "ident":
            self.err("function name")
        self.take("(")
        params = []
        while not self.at(")"):
            k, p, _ = self.take()
            if k != "ident":
                self.err("parameter name")
            params.append(p)
            if self.at(","):
                self.take()
        self.take(")")
        locs = []
        while self.peek()[0] == "ident" and self.peek()[1] in ("local", "static", "instance", "globals", "global"):
            kind = self.take()[1]
            if kind not in ("local", "static"):
                self.err(f"{kind}() is not supported by the test interpreter")
            self.take("(")
            while not self.at(")"):
                k, p, _ = self.take()
                if k != "ident":
                    self.err("local name")
                locs.append(p)
                if self.at(","):
                    self.take()
            self.take(")")
        self.take("(")
        body = self.program(stop=(")",))
        self.take(")")
        return ("function", name, params, locs, body, line)

    def ifelse(self):
        c = self.logical()
        if self.at("?"):
            self.take()
            if self.at(":"):
                self.take()
                b = self.ifelse()
                return ("if", c, None, b)
            a = self.ifelse()
            if self.at(":"):
                self.take()
                b = self.ifelse()
                return ("if", c, a, b)
            return ("if", c, a, None)
        return c

    def logical(self):
        left = self.cmp()
        while self.peek()[0] == "op" and self.peek()[1] in ("&&", "||"):
            op = self.take()[1]
            right = self.cmp()
            left = ("and" if op == "&&" else "or", left, right)
        return left

    def binary_level(self, ops, nxt):
        left = nxt()
        while self.peek()[0] == "op" and self.peek()[1] in ops:
            op = self.take()[1]
            right = nxt()
            left = ("bin", op, left, right)
        return left

    def cmp(self):
        return self.binary_level(("<", ">", "<=", ">=", "==", "===", "!=", "!=="), self.andor)

    def andor(self):
        return self.binary_level(("&", "|", "~"), self.add)

    def add(self):
        return self.binary_level(("+",), self.sub)

    def sub(self):
        return self.binary_level(("-",), self.mul)

    def mul(self):
        return self.binary_level(("*",), self.div)

    def div(self):
        return self.binary_level(("/",), self.mod)

    def mod(self):
        return self.binary_level(("%", "<<", ">>"), self.pow)

    def pow(self):
        return self.binary_level(("^",), self.unary)

    def unary(self):
        if self.peek()[0] == "op" and self.peek()[1] in ("-", "+", "!"):
            op = self.take()[1]
            e = self.unary()
            if op == "+":
                return e
            return ("neg", e) if op == "-" else ("not", e)
        return self.assignment()

    ASSIGN = ("=", "+=", "-=", "*=", "/=", "%=", "^=", "|=", "&=", "~=")

    def assignment(self):
        e = self.postfix()
        if self.peek()[0] == "op" and self.peek()[1] in self.ASSIGN:
            if e[0] == "call" and e[1].lower() == "slider" and len(e[2]) == 1:
                # slider(i) = v: REAPER's way to set a slider by number
                e = ("slider", e[2][0])
            if e[0] not in ("var", "mem", "strvar", "slider"):
                self.err("cannot assign to this")
            op = self.take()[1]
            rhs = self.ifelse()
            return ("assign", op, e, rhs)
        return e

    def postfix(self):
        e = self.primary()
        while self.at("["):
            self.take()
            idx = self.program(stop=("]",)) if not self.at("]") else ("num", 0.0)
            self.take("]")
            e = ("mem", e, idx)
        return e

    def primary(self):
        k, text, line = self.peek()
        if k == "num":
            self.take()
            return ("num", float(text))
        if k == "hex":
            self.take()
            return ("num", float(int(text, 16)))
        if k == "char":
            self.take()
            return ("num", char_value(text[1:-1]))
        if k == "dollar":
            self.take()
            body = text[1:]
            if body == "pi":
                return ("num", math.pi)
            if body == "e":
                return ("num", math.e)
            if body == "phi":
                return ("num", 1.618033988749895)
            if body.startswith("x"):
                return ("num", float(int(body[1:], 16)))
            return ("num", float(ord(body[1])))
        if k == "str":
            parts = []
            while self.peek()[0] == "str":
                parts.append(unescape(self.take()[1][1:-1]))
            return ("strlit", "".join(parts))
        if k == "ident":
            self.take()
            if text.startswith("#"):
                return ("strvar", text)
            if self.at("("):
                self.take()
                args = []
                if text in ("loop", "while"):
                    # each argument is a sequence
                    while not self.at(")"):
                        args.append(self.program(stop=(",", ")")))
                        if self.at(","):
                            self.take()
                    self.take(")")
                    if text == "while" and self.at("(") and len(args) == 1:
                        self.take()
                        body = self.program(stop=(")",))
                        self.take(")")
                        return ("while2", args[0], body)
                    return (text, args, line)
                while not self.at(")"):
                    args.append(self.program(stop=(",", ")")))
                    if self.at(","):
                        self.take()
                self.take(")")
                return ("call", text, args, line)
            return ("var", text)
        if k == "op" and text == "(":
            self.take()
            e = self.program(stop=(")",))
            self.take(")")
            return e
        self.err("unexpected")


# --------------------------------------------------------------------------
# Runtime

def truth(x):
    return x >= CLOSE or x <= -CLOSE


def i64(x):
    try:
        return int(x)
    except (OverflowError, ValueError):
        return 0


def fmt_c(fmt, args, getstr):
    """C-style printf, as EEL2's sprintf reads it."""
    out = []
    ai = 0
    i = 0
    while i < len(fmt):
        c = fmt[i]
        if c != "%":
            out.append(c)
            i += 1
            continue
        m = re.match(r"%([-+ 0#]*)(\d*)(?:\.(\d+))?([diuxXcfeEgGs%])", fmt[i:])
        if not m:
            raise EelError(f"sprintf format {fmt!r}")
        flags, width, prec, conv = m.groups()
        i += m.end()
        if conv == "%":
            out.append("%")
            continue
        v = args[ai] if ai < len(args) else 0.0
        ai += 1
        spec = "%" + flags + width + ("." + prec if prec is not None else "")
        if conv in "diu":
            out.append((spec + "d") % i64(v))
        elif conv in "xX":
            out.append((spec + conv) % (i64(v) & 0xFFFFFFFF))
        elif conv == "c":
            out.append(chr(int(v)))
        elif conv == "s":
            out.append((spec + "s") % getstr(v))
        else:
            out.append((spec + conv) % v)
    return "".join(out)


class VM:
    """One JSFX instance's EEL2 state: variables, memory, strings, functions."""

    def __init__(self, maxmem=8 * 1024 * 1024):
        self.vars = {}           # name -> index into V
        self.V = []
        self.mem = array("d", bytes(8 * maxmem))
        self.maxmem = maxmem
        self.strings = {}        # id -> str
        self.named = {}          # "#name" -> id
        self.next_lit = 20000
        self.next_named = 90000
        self.funcs = {}          # name -> (params, slots, body)
        self.builtins = {}       # name -> (fn, refs)  refs: arg indices passed by reference
        self.calls = {}          # name -> count, for tests
        self.install_core()

    # -- variables
    def slot(self, name):
        name = name.lower()
        i = self.vars.get(name)
        if i is None:
            i = len(self.V)
            self.vars[name] = i
            self.V.append(0.0)
        return i

    def __getitem__(self, name):
        return self.V[self.slot(name)]

    def __setitem__(self, name, v):
        self.V[self.slot(name)] = float(v)

    # -- strings
    def getstr(self, v):
        idx = int(v + CLOSE)
        if idx in self.strings:
            return self.strings[idx]
        if 0 <= idx < 1024:
            return ""
        raise EelError(f"{v} is not a string")

    def setstr(self, v, s):
        idx = int(v + CLOSE)
        if not (0 <= idx < 1024 or idx in self.strings):
            raise EelError(f"cannot write string {v}")
        if idx >= 20000 and idx < 90000:
            raise EelError("cannot write to a string literal")
        self.strings[idx] = s
        return float(idx)

    def named_id(self, name):
        name = name.lower()
        if name == "#":
            i = self.next_named
            self.next_named += 1
            self.strings[i] = ""
            return i
        if name not in self.named:
            self.named[name] = self.next_named
            self.strings[self.next_named] = ""
            self.next_named += 1
        return self.named[name]

    # -- memory
    def addr(self, x):
        a = x + CLOSE
        if a < 0 or a != a:
            return -1
        a = int(a)
        return a if a < self.maxmem else -1

    def rd(self, x):
        a = self.addr(x)
        return self.mem[a] if a >= 0 else 0.0

    def wr(self, x, v):
        a = self.addr(x)
        if a >= 0:
            self.mem[a] = v

    def builtin(self, name, refs=()):
        def deco(fn):
            self.builtins[name] = (fn, tuple(refs))
            return fn
        return deco

    def install_core(self):
        B = self.builtin
        m = math

        def safe(f):
            def g(*a):
                try:
                    return float(f(*a))
                except (ValueError, OverflowError, ZeroDivisionError):
                    return float("nan")
            return g
        for name, f in {
            "sin": m.sin, "cos": m.cos, "tan": m.tan, "asin": m.asin, "acos": m.acos,
            "atan": m.atan, "atan2": m.atan2, "sqrt": lambda x: m.sqrt(abs(x)),
            "exp": m.exp, "log": m.log, "log10": m.log10, "abs": abs,
            "floor": m.floor, "ceil": m.ceil, "sqr": lambda x: x * x,
            "min": min, "max": max, "pow": m.pow,
            "sign": lambda x: (x > 0) - (x < 0), "invsqrt": lambda x: 1 / m.sqrt(x),
        }.items():
            self.builtins[name] = (safe(f), ())

        @B("memset")
        def memset(dst, v, n):
            d, n = self.addr(dst), int(n)
            if d >= 0 and n > 0:
                n = min(n, self.maxmem - d)
                self.mem[d:d + n] = array("d", [v]) * n
            return dst

        @B("memcpy")
        def memcpy(dst, src, n):
            d, s, n = self.addr(dst), self.addr(src), int(n)
            if d >= 0 and s >= 0 and n > 0:
                n = min(n, self.maxmem - d, self.maxmem - s)
                self.mem[d:d + n] = self.mem[s:s + n]
            return dst

        @B("freembuf")
        def freembuf(n):
            return n

        def fft_core(start, size, inverse):
            s, n = self.addr(start), int(size)
            if n not in (16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768):
                raise EelError(f"fft size {n}")
            x = np.frombuffer(self.mem, dtype=np.float64, count=2 * n, offset=8 * s).copy()
            z = x[0::2] + 1j * x[1::2]
            # REAPER's ifft is unscaled: ifft(fft(x)) is size * x
            y = np.fft.ifft(z) * n if inverse else np.fft.fft(z)
            out = np.empty(2 * n)
            out[0::2], out[1::2] = y.real, y.imag
            self.mem[s:s + 2 * n] = array("d", out.tobytes())
            return start

        # The test FFT keeps natural order, so fft_permute/fft_ipermute are
        # no-ops here: the scripts must call them exactly as REAPER needs
        # (permute after fft, ipermute before ifft). counted, so a test can
        # hold that they are called.
        B("fft")(lambda a, n: fft_core(a, n, False))
        B("ifft")(lambda a, n: fft_core(a, n, True))
        B("fft_permute")(lambda a, n: a)
        B("fft_ipermute")(lambda a, n: a)

        @B("rand")
        def rand(x=1.0):
            self.seed = (self.seed * 1103515245 + 12345) & 0x7FFFFFFF
            return self.seed / 2147483648.0 * x
        self.seed = 1

        @B("time_precise")
        def time_precise():
            return self.clock

        @B("time")
        def time_():
            return math.floor(self.clock)
        self.clock = 0.0

        # strings
        @B("strlen")
        def strlen(s):
            return float(len(self.getstr(s)))

        @B("strcpy")
        def strcpy(d, s):
            return self.setstr(d, self.getstr(s))

        @B("strcat")
        def strcat(d, s):
            return self.setstr(d, self.getstr(d) + self.getstr(s))

        @B("strncpy")
        def strncpy(d, s, n):
            return self.setstr(d, self.getstr(s)[:max(0, int(n))])

        @B("strcmp")
        def strcmp(a, b):
            a, b = self.getstr(a), self.getstr(b)
            return float((a > b) - (a < b))

        @B("stricmp")
        def stricmp(a, b):
            a, b = self.getstr(a).lower(), self.getstr(b).lower()
            return float((a > b) - (a < b))

        @B("strcpy_from")
        def strcpy_from(d, s, off):
            return self.setstr(d, self.getstr(s)[int(off):])

        @B("str_getchar")
        def str_getchar(s, off):
            st = self.getstr(s)
            off = int(off)
            if off < 0:
                off += len(st)
            return float(ord(st[off])) if 0 <= off < len(st) else 0.0

        def sprintf(d, f, *args):
            return self.setstr(d, fmt_c(self.getstr(f), args, self.getstr))
        self.builtins["sprintf"] = (sprintf, ())

    # -- compiling
    def compile(self, node, fname=None, scope=None):
        """Compile a parsed node to a Python closure. scope maps a name to
        its storage slot inside a function (parameters and locals)."""
        c = lambda n: self.compile(n, fname, scope)
        k = node[0]
        V = self.V

        if k == "num":
            v = node[1]
            return lambda: v
        if k == "strlit":
            i = self.next_lit
            self.next_lit += 1
            self.strings[i] = node[1]
            v = float(i)
            return lambda: v
        if k == "strvar":
            v = float(self.named_id(node[1]))
            return lambda: v
        if k == "var":
            i = self.resolve(node[1], scope)
            return lambda: V[i]
        if k == "seq":
            # in order: a function exists from its definition on, as EEL2
            # compiles it
            fs = []
            for n in node[1]:
                if n[0] == "function":
                    self.define(n)
                else:
                    fs.append(c(n))
            if not fs:
                return lambda: 0.0
            if len(fs) == 1:
                return fs[0]

            def seq():
                r = 0.0
                for f in fs:
                    r = f()
                return r
            return seq
        if k == "function":
            self.define(node)
            return lambda: 0.0
        if k == "if":
            cf = c(node[1])
            a = c(node[2]) if node[2] is not None else (lambda: 0.0)
            b = c(node[3]) if node[3] is not None else (lambda: 0.0)
            return lambda: a() if truth(cf()) else b()
        if k == "and":
            a, b = c(node[1]), c(node[2])
            return lambda: 1.0 if (truth(a()) and truth(b())) else 0.0
        if k == "or":
            a, b = c(node[1]), c(node[2])
            return lambda: 1.0 if (truth(a()) or truth(b())) else 0.0
        if k == "neg":
            a = c(node[1])
            return lambda: -a()
        if k == "not":
            a = c(node[1])
            return lambda: 0.0 if truth(a()) else 1.0
        if k == "bin":
            return self.binop(node[1], c(node[2]), c(node[3]))
        if k == "mem":
            base, idx = c(node[1]), c(node[2])
            rd = self.rd
            return lambda: rd(base() + idx())
        if k == "assign":
            return self.assign(node, c, scope)
        if k == "loop":
            args = node[1]
            if len(args) != 2:
                raise EelError("loop(n, code)")
            n, body = c(args[0]), c(args[1])

            def loop_():
                cnt = int(n())
                if cnt > 1000000:
                    raise EelError("loop over a million")
                r = 0.0
                for _ in range(cnt):
                    r = body()
                return r
            return loop_
        if k == "while":
            args = node[1]
            if len(args) != 1:
                raise EelError("while(code)")
            body = c(args[0])

            def while_():
                for _ in range(1000001):
                    if not truth(body()):
                        return 0.0
                raise EelError("while ran over a million times")
            return while_
        if k == "while2":
            cond, body = c(node[1]), c(node[2])

            def while2():
                for _ in range(1000001):
                    if not truth(cond()):
                        return 0.0
                    body()
                raise EelError("while ran over a million times")
            return while2
        if k == "call":
            return self.call(node, c, scope)
        raise EelError(f"cannot compile {k}")

    def resolve(self, name, scope):
        name = name.lower()
        if scope and name in scope:
            return scope[name]
        return self.slot(name)

    def binop(self, op, a, b):
        if op == "+":
            return lambda: a() + b()
        if op == "-":
            return lambda: a() - b()
        if op == "*":
            return lambda: a() * b()
        if op == "/":
            def div():
                x, y = a(), b()
                if y == 0:
                    return 0.0 if x == 0 else math.copysign(float("inf"), x)
                return x / y
            return div
        if op == "%":
            def mod():
                x, y = a(), b()
                yi = i64(abs(y))
                return float(i64(abs(x)) % yi) if yi else 0.0
            return mod
        if op == "^":
            def pw():
                try:
                    return float(math.pow(a(), b()))
                except (ValueError, OverflowError, ZeroDivisionError):
                    return float("nan")
            return pw
        if op == "&":
            return lambda: float(i64(a()) & i64(b()))
        if op == "|":
            return lambda: float(i64(a()) | i64(b()))
        if op == "~":
            return lambda: float(i64(a()) ^ i64(b()))
        if op == "<<":
            return lambda: float((i64(a()) << (i64(b()) & 63)) & 0xFFFFFFFF)
        if op == ">>":
            return lambda: float(i64(a()) >> (i64(b()) & 63))
        if op == "<":
            return lambda: 1.0 if a() < b() else 0.0
        if op == ">":
            return lambda: 1.0 if a() > b() else 0.0
        if op == "<=":
            return lambda: 1.0 if a() <= b() else 0.0
        if op == ">=":
            return lambda: 1.0 if a() >= b() else 0.0
        if op == "==":
            return lambda: 1.0 if abs(a() - b()) < CLOSE else 0.0
        if op == "!=":
            return lambda: 0.0 if abs(a() - b()) < CLOSE else 1.0
        if op == "===":
            return lambda: 1.0 if a() == b() else 0.0
        if op == "!==":
            return lambda: 1.0 if a() != b() else 0.0
        raise EelError(op)

    def assign(self, node, c, scope):
        _, op, target, rhs = node
        r = c(rhs)
        combine = None
        if op != "=":
            combine = self.binop(op[:-1], lambda: self._lhs, lambda: self._rhs)
        if target[0] == "strvar":
            sid = float(self.named_id(target[1]))
            if op == "=":
                return lambda: self.setstr(sid, self.getstr(r()))
            if op == "+=":
                return lambda: self.setstr(sid, self.getstr(sid) + self.getstr(r()))
            raise EelError("string op " + op)
        if target[0] == "slider":
            idx = c(target[1])
            V = self.V

            def setslider():
                n = int(idx() + CLOSE)
                if not 1 <= n <= 256:
                    raise EelError(f"slider({n}) does not exist")
                k = self.slot(f"slider{n}")
                rv = r()
                if combine is None:
                    v = rv
                else:
                    self._lhs, self._rhs = V[k], rv
                    v = combine()
                V[k] = v
                return v
            return setslider
        if target[0] == "var":
            i = self.resolve(target[1], scope)
            V = self.V
            if combine is None:
                def set_():
                    v = r()
                    V[i] = v
                    return v
                return set_

            def setop():
                rv = r()
                self._lhs, self._rhs = V[i], rv
                v = combine()
                V[i] = v
                return v
            return setop
        # memory
        base, idx = c(target[1]), c(target[2])
        rd, wr = self.rd, self.wr

        def setmem():
            a = base() + idx()
            rv = r()
            if combine is None:
                v = rv
            else:
                self._lhs, self._rhs = rd(a), rv
                v = combine()
            wr(a, v)
            return v
        return setmem

    # JSFX's own functions, which a script may not define again
    RESERVED = {"slider", "spl", "midirecv", "midisend", "file_open", "file_mem", "file_var",
                "file_avail", "file_riff", "file_close", "export_buffer_to_project",
                "get_host_placement", "sliderchange", "slider_automate", "slider_show"}

    def define(self, node):
        _, name, params, locs, body, line = node
        name = name.lower()
        if name in self.builtins or name in self.RESERVED:
            raise EelError(f"line {line}: {name} is a built-in function and cannot be defined")
        scope = {}
        for p in params + locs:
            scope[p.lower()] = self.slot(f"{name}::{p.lower()}")
        slots = [scope[p.lower()] for p in params]
        entry = [params, slots, None]
        self.defining = {name}
        entry[2] = self.compile(body, name, scope)
        self.defining = set()
        self.funcs[name] = entry

    def call(self, node, c, scope):
        _, name, args, line = node
        lname = name.lower()
        argf = [c(a) for a in args]
        calls = self.calls
        if lname in self.funcs or lname not in self.builtins:
            # a user function: EEL2 needs it defined before this call
            if lname not in self.funcs and lname not in getattr(self, "defining", ()):
                raise EelError(f"line {line}: {name} is called before it is defined")
            if lname in self.funcs and len(args) != len(self.funcs[lname][0]):
                raise EelError(f"line {line}: '{name}' needs {len(self.funcs[lname][0])} parms, given {len(args)}")
            V = self.V

            def ucall():
                f = self.funcs.get(lname)
                if f is None:
                    raise EelError(f"line {line}: unknown function {name}")
                params, slots, body = f
                if len(argf) != len(params):
                    raise EelError(f"line {line}: {name} takes {len(params)} arguments, given {len(argf)}")
                vals = [a() for a in argf]
                for s, v in zip(slots, vals):
                    V[s] = v
                calls[lname] = calls.get(lname, 0) + 1
                return body()
            return ucall
        fn, refs = self.builtins[lname]
        if refs:
            # by-reference arguments: pass setters for those
            setters = {}
            for ri in refs:
                if ri < len(args):
                    a = args[ri]
                    if a[0] == "seq" and len(a[1]) == 1:
                        a = a[1][0]
                    if a[0] != "var":
                        raise EelError(f"line {line}: {name} argument {ri + 1} must be a variable")
                    setters[ri] = self.resolve(a[1], scope)
            V = self.V

            def rcall():
                vals = [a() for a in argf]
                calls[lname] = calls.get(lname, 0) + 1
                out = fn(*vals)
                ret, outs = out if isinstance(out, tuple) else (out, {})
                for ri, v in outs.items():
                    if ri in setters:
                        V[setters[ri]] = float(v)
                return float(ret)
            return rcall

        def bcall():
            vals = [a() for a in argf]
            calls[lname] = calls.get(lname, 0) + 1
            return float(fn(*vals))
        return bcall

    def run_src(self, src, name="?"):
        tree = Parser(lex(src, name), name).program()
        return self.compile(tree)


def _fft(x, inverse):
    n = len(x)
    if n == 1:
        return list(x)
    even = _fft(x[0::2], inverse)
    odd = _fft(x[1::2], inverse)
    sgn = 1 if inverse else -1
    out = [0j] * n
    for k in range(n // 2):
        t = complex(math.cos(sgn * 2 * math.pi * k / n), math.sin(sgn * 2 * math.pi * k / n)) * odd[k]
        out[k] = even[k] + t
        out[k + n // 2] = even[k] - t
    return out


# --------------------------------------------------------------------------
# JSFX

SLIDER_RE = re.compile(r"^slider(\d+):(?:([A-Za-z_][A-Za-z_0-9]*)=)?([-\d.]+)<([^>]*)>(.*)$")


class JSFX:
    """Loads a .jsfx with its imports into a VM and runs its sections."""

    def __init__(self, path, srate=48000.0, gfx=None, host=None):
        self.path = path
        self.dir = os.path.dirname(path)
        self.sections = {}       # name -> list of (src, file)
        self.sliders = {}        # n -> dict
        self.options = {}
        self.desc = None
        self.gfx_size = (0, 0)
        self.imports = []
        self._read(path, top=True)
        maxmem = int(float(self.options.get("maxmem", 8 * 1024 * 1024)))
        self.vm = VM(maxmem)
        vm = self.vm
        self.midi_in = []        # (offset, m1, m2, m3)
        self.midi_out = []
        self.automated = []
        self.exports = []
        self.files = {}
        self.host = host or {}
        from gfx_mock import Gfx  # noqa
        self.gfx = gfx or Gfx(self)
        self.gfx.install(vm)
        self._install_jsfx()
        vm["srate"] = srate
        vm["samplesblock"] = 64
        vm["num_ch"] = 2
        vm["play_state"] = 0
        vm["tempo"] = 120
        for n, s in self.sliders.items():
            vm[f"slider{n}"] = s["default"]
        self.compiled = {}
        for sec, parts in self.sections.items():
            fs = [vm.run_src(src, f"{os.path.basename(f)}@{sec}") for src, f in parts]
            self.compiled[sec] = fs

    # -- reading
    def _read(self, path, top):
        src = open(path, encoding="utf-8").read()
        cur = None
        buf = []
        for line in src.split("\n"):
            s = line.strip()
            if s.startswith("@"):
                if cur:
                    self._add(cur, buf, path, top)
                head = s[1:].split()
                cur = head[0]
                if cur == "gfx" and len(head) >= 3:
                    self.gfx_size = (int(head[1]), int(head[2]))
                buf = []
                continue
            if cur is None:
                self._header(s, top)
            else:
                buf.append(line)
        if cur:
            self._add(cur, buf, path, top)

    def _add(self, sec, buf, path, top):
        if not top and sec != "init":
            raise EelError(f"{path}: imports here carry only @init (functions)")
        lst = self.sections.setdefault(sec, [])
        lst.append(("\n".join(buf), path))

    def _header(self, s, top):
        if not s or s.startswith("//"):
            return
        if s.startswith("desc:"):
            self.desc = s[5:].strip()
        elif s.startswith("import "):
            name = s[7:].strip()
            p = os.path.join(self.dir, name)
            if not os.path.exists(p):
                raise EelError(f"cannot find import {name}")
            self.imports.append(name)
            self._read(p, top=False)
        elif s.startswith("options:"):
            for kv in s[8:].split():
                k, _, v = kv.partition("=")
                self.options[k] = v or "1"
        elif s.startswith("slider"):
            m = SLIDER_RE.match(s)
            if not m:
                raise EelError(f"cannot read slider line {s!r}")
            n, var, dflt, rng, name = m.groups()
            if var:
                raise EelError("use slider1.. names (older REAPERs)")
            parts = rng.split(",")
            lo, hi = float(parts[0]), float(parts[1])
            step, opts = 0.0, None
            shape = None
            if len(parts) > 2:
                st = ",".join(parts[2:])
                # REAPER 6.74's shapes after the step: 0.1:log=1000, 1:sqr
                mm = re.match(r"^([-\d.]*):(log|sqr|pow)(!?)(=[-\d.]+)?$", st)
                if mm:
                    st, shape = mm.group(1), mm.group(2)
                mm = re.match(r"([-\d.]*)\{(.*)\}", st)
                if mm:
                    step = float(mm.group(1) or 1)
                    opts = mm.group(2).split(",")
                else:
                    step = float(st)
            self.sliders[int(n)] = dict(default=float(dflt), lo=lo, hi=hi, step=step,
                                        opts=opts, name=name, shape=shape)
        elif s.startswith(("in_pin:", "out_pin:", "author:", "version:", "tags:",
                           "provides:", "about:", "changelog:", "filename:")):
            pass
        elif top and s.startswith(("//",)):
            pass
        else:
            raise EelError(f"unknown header line {s!r}")

    # -- host functions
    def _install_jsfx(self):
        vm = self.vm
        B = vm.builtin

        @B("midirecv", refs=(0, 1, 2, 3))
        def midirecv(off, a, b, c_):
            if not self.midi_in:
                return 0.0
            o, m1, m2, m3 = self.midi_in.pop(0)
            return 1.0, {0: o, 1: m1, 2: m2, 3: m3}

        @B("midisend")
        def midisend(off, m1, m2, m3=0):
            self.midi_out.append((off, m1, m2, m3))
            return 1.0

        @B("export_buffer_to_project")
        def export(buf, n, nch, sr, track, flags=0, tempo=0, planar=0):
            if self.section != "gfx":
                raise EelError("export_buffer_to_project outside @gfx")
            a = vm.addr(buf)
            data = list(vm.mem[a:a + int(n) * int(nch)])
            self.exports.append(dict(data=data, n=n, nch=nch, srate=sr, track=track, flags=flags))
            return 1.0

        @B("get_host_placement")
        def get_host_placement(*a):
            return float(self.host.get("track", 0))

        @B("slider")
        def slider_(i):
            n = int(i + CLOSE)
            if not 1 <= n <= 256:
                raise EelError(f"slider({n}) does not exist")
            return vm.V[vm.slot(f"slider{n}")]

        @B("slider_automate")
        def slider_automate(mask, end=0):
            # which sliders REAPER is told were moved (bit n-1 for slider n)
            self.automated.append(int(mask))
            return 0.0

        @B("sliderchange")
        def sliderchange(mask):
            return 0.0

        # files: opened by name (drag and drop gives a path)
        @B("file_open")
        def file_open(s):
            name = vm.getstr(s)
            f = self.host.get("files", {}).get(name)
            if f is None:
                return -1.0
            h = len(self.files) + 1
            self.files[h] = dict(pos=0, **f)
            return float(h)

        @B("file_riff", refs=(1, 2))
        def file_riff(h, nch, sr):
            f = self.files.get(int(h))
            if not f:
                return h, {1: 0, 2: 0}
            return h, {1: f["nch"], 2: f["srate"]}

        @B("file_avail")
        def file_avail(h):
            if int(h) == 0:
                return -1.0 if self.ser_write else float(len(self.ser) - self.ser_pos)
            f = self.files.get(int(h))
            return float(len(f["data"]) - f["pos"]) if f else 0.0

        @B("file_mem")
        def file_mem(h, addr, n):
            n = int(n)
            a = vm.addr(addr)
            if int(h) == 0:
                if self.ser_write:
                    for k in range(n):
                        self.ser.append(struct.unpack("<f", struct.pack("<f", vm.mem[a + k]))[0])
                    return float(n)
                got = self.ser[self.ser_pos:self.ser_pos + n]
                self.ser_pos += len(got)
                vm.mem[a:a + len(got)] = array("d", got)
                return float(len(got))
            f = self.files[int(h)]
            got = f["data"][f["pos"]:f["pos"] + n]
            f["pos"] += len(got)
            vm.mem[a:a + len(got)] = array("d", got)
            return float(len(got))

        @B("file_var", refs=(1,))
        def file_var(h, v):
            if int(h) == 0:
                if self.ser_write:
                    self.ser.append(struct.unpack("<f", struct.pack("<f", v))[0])
                    return 1.0, {}
                if self.ser_pos < len(self.ser):
                    x = self.ser[self.ser_pos]
                    self.ser_pos += 1
                    return 1.0, {1: x}
                return 0.0, {1: 0.0}
            f = self.files[int(h)]
            if f["pos"] < len(f["data"]):
                x = f["data"][f["pos"]]
                f["pos"] += 1
                return 1.0, {1: x}
            return 0.0, {1: 0.0}

        @B("file_close")
        def file_close(h):
            self.files.pop(int(h), None)
            return 0.0

        self.ser, self.ser_pos, self.ser_write = [], 0, False
        self.section = None

    # -- running
    def run(self, sec):
        self.section = sec
        for f in self.compiled.get(sec, []):
            f()
        self.section = None

    def init(self):
        self.run("init")
        self.run("slider")

    def set_slider(self, n, v):
        self.vm[f"slider{n}"] = v
        self.run("slider")

    def block(self, n, inputs=None, midi=()):
        """One audio block of n samples; returns (left, right)."""
        vm = self.vm
        vm["samplesblock"] = n
        self.midi_in = sorted(midi, key=lambda e: e[0])  # stable: same-offset events keep their order
        self.run("block")
        L, R = [], []
        f = self.compiled.get("sample", [])
        s0, s1 = vm.slot("spl0"), vm.slot("spl1")
        V = vm.V
        self.section = "sample"
        for i in range(n):
            if inputs:
                V[s0], V[s1] = inputs[0][i], inputs[1][i]
            else:
                V[s0] = V[s1] = 0.0
            for g in f:
                g()
            L.append(V[s0])
            R.append(V[s1])
        self.section = None
        return L, R

    def save(self):
        self.ser, self.ser_pos, self.ser_write = [], 0, True
        self.run("serialize")
        self.ser_write = False
        return list(self.ser)

    def load(self, data):
        self.ser, self.ser_pos, self.ser_write = list(data), 0, False
        self.run("serialize")
