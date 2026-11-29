"""
PW2 - Lexical analyzer using an NFA  (one file: code + explanations)
==========================================================
HOW TO RUN:   python PW2_lexer_nfa.py

WHAT YOU GET WHEN YOU RUN IT:
  1) The list of NODES (states) and TRANSITIONS of the NFA
  2) A TRACE: active nodes after each character of the input
  3) TOKENS, LEXICAL ERRORS, TOKEN STATISTICS
  4) A DOT text -> paste it in https://edotor.net to SEE the NFA drawing

IDEA:
  - Each token type (NUMBER, IDENTIFIER, ...) has its own small NFA.
  - All small NFAs start from ONE start node q0 using epsilon (ε) moves.
  - To read the input we follow ALL possible paths at the same time
    (set of active nodes) and keep the LONGEST match (maximal munch).
  - No regular expressions (re) are used.
"""
import string
from collections import Counter

KEYWORDS = {"if", "else", "while", "int", "float"}

# If two token types match the same length, the first one in this list wins
PRIORITY = ["COMMENT", "INVALID_ID", "NUMBER", "IDENTIFIER", "OPERATOR",
            "ASSIGNMENT", "SEPARATOR", "WHITESPACE", "INVALID"]

# ------------------------------------------------------------------
# PART 1: SYMBOLS on the arrows
# A symbol = (name shown on the arrow, test function on a character)
# EPS (None) = epsilon move (move without reading a character)
# ------------------------------------------------------------------
EPS = None
def ch(c):          return (c, lambda x: x == c)
def one_of(chars):  return (chars, lambda x: x in chars)
DIGIT  = ("digit",        lambda x: x in string.digits)
LETTER = ("letter",       lambda x: x in string.ascii_letters + "_")
ALNUM  = ("letter|digit", lambda x: x in string.ascii_letters + string.digits + "_")
NOT_NL = ("any-but-\\n",  lambda x: x != "\n")
SPACE  = ("space",        lambda x: x.isspace())
ANY    = ("any",          lambda x: True)


# ------------------------------------------------------------------
# PART 2: THE NFA STRUCTURE
# names[s]  = name of node s       (ex: "NUMBER.2")
# trans[s]  = list of (symbol, target node)
# accept    = {final node: token type}   (double circles in the drawing)
# ------------------------------------------------------------------
class NFA:
    def __init__(self):
        self.names = []
        self.trans = []
        self.accept = {}
        self.counter = Counter()
        self.start = self.new_state("q0")      # the single start node

    def new_state(self, label):
        self.names.append(label)
        self.trans.append([])
        return len(self.names) - 1

    def add(self, src, sym, dst):
        self.trans[src].append((sym, dst))


# ------------------------------------------------------------------
# PART 3: BUILD THE NFA (one small automaton per token type)
# ------------------------------------------------------------------
def build_nfa():
    nfa = NFA()

    def state(token):                   # create node named TOKEN.k
        nfa.counter[token] += 1
        return nfa.new_state(f"{token}.{nfa.counter[token]}")

    def begin(token):                   # q0 --ε--> first node of the token
        s = state(token)
        nfa.add(nfa.start, EPS, s)
        return s

    def final(s, token):                # mark node as accepting
        nfa.accept[s] = token

    # COMMENT : // followed by anything except newline
    a, b, c = begin("COMMENT"), state("COMMENT"), state("COMMENT")
    nfa.add(a, ch("/"), b)
    nfa.add(b, ch("/"), c)
    nfa.add(c, NOT_NL, c)
    final(c, "COMMENT")

    # INVALID_ID : digits then a letter (ex: 2x)  -> THE FIX FOR TEST 4
    a, b, c = begin("INVALID_ID"), state("INVALID_ID"), state("INVALID_ID")
    nfa.add(a, DIGIT, b)
    nfa.add(b, DIGIT, b)
    nfa.add(b, LETTER, c)
    nfa.add(c, ALNUM, c)
    final(c, "INVALID_ID")

    # NUMBER : digit+ ( . digit+ )?   (integer or real)
    a, b, c, d = (begin("NUMBER"), state("NUMBER"),
                  state("NUMBER"), state("NUMBER"))
    nfa.add(a, DIGIT, b)
    nfa.add(b, DIGIT, b)
    nfa.add(b, ch("."), c)
    nfa.add(c, DIGIT, d)
    nfa.add(d, DIGIT, d)
    final(b, "NUMBER")                  # integer part only
    final(d, "NUMBER")                  # with decimal part

    # IDENTIFIER : letter (letter|digit)*
    a, b = begin("IDENTIFIER"), state("IDENTIFIER")
    nfa.add(a, LETTER, b)
    nfa.add(b, ALNUM, b)
    final(b, "IDENTIFIER")

    # OPERATOR : + - * / < >   and   == != <= >=
    a, b, c = begin("OPERATOR"), state("OPERATOR"), state("OPERATOR")
    nfa.add(a, one_of("+-*/<>"), b)
    nfa.add(a, one_of("=!<>"), c)
    nfa.add(c, ch("="), b)
    final(b, "OPERATOR")

    # ASSIGNMENT : =
    a, b = begin("ASSIGNMENT"), state("ASSIGNMENT")
    nfa.add(a, ch("="), b)
    final(b, "ASSIGNMENT")

    # SEPARATOR : ; , ( ) { }
    a, b = begin("SEPARATOR"), state("SEPARATOR")
    nfa.add(a, one_of(";,(){}"), b)
    final(b, "SEPARATOR")

    # WHITESPACE : one or more spaces / tabs / newlines
    a, b = begin("WHITESPACE"), state("WHITESPACE")
    nfa.add(a, SPACE, b)
    nfa.add(b, SPACE, b)
    final(b, "WHITESPACE")

    # INVALID : any single character (catch-all, like the old "." pattern)
    a, b = begin("INVALID"), state("INVALID")
    nfa.add(a, ANY, b)
    final(b, "INVALID")

    return nfa


# ------------------------------------------------------------------
# PART 4: SIMULATING THE NFA
# ------------------------------------------------------------------
def eps_closure(nfa, states):
    """All nodes reachable from 'states' using only ε moves."""
    closure, stack = set(states), list(states)
    while stack:
        s = stack.pop()
        for sym, t in nfa.trans[s]:
            if sym is EPS and t not in closure:
                closure.add(t)
                stack.append(t)
    return closure


def move(nfa, states, c):
    """Nodes reached from 'states' by reading character c."""
    return {t for s in states for sym, t in nfa.trans[s]
            if sym is not EPS and sym[1](c)}


def longest_match(nfa, text, pos, verbose=False):
    """Longest lexeme starting at pos. Returns (token type, end position)."""
    current = eps_closure(nfa, {nfa.start})
    last, i = None, pos
    while i < len(text):
        current = eps_closure(nfa, move(nfa, current, text[i]))
        if not current:                 # no path left -> stop
            break
        i += 1
        if verbose:                     # show the active nodes
            print(f"   {text[i-1]!r} -> {sorted(nfa.names[s] for s in current)}")
        found = [nfa.accept[s] for s in current if s in nfa.accept]
        if found:                       # remember the longest accepted match
            last = (min(found, key=PRIORITY.index), i)
    return last


# ------------------------------------------------------------------
# PART 5: DISPLAY THE NFA (text + drawing)
# ------------------------------------------------------------------
def print_nfa(nfa):
    print("NODES (STATES):")
    for s, name in enumerate(nfa.names):
        mark = f"   [accept: {nfa.accept[s]}]" if s in nfa.accept else ""
        print(f"  {name}{mark}")
    print("\nTRANSITIONS:")
    for s in range(len(nfa.names)):
        for sym, t in nfa.trans[s]:
            label = "ε" if sym is EPS else sym[0]
            print(f"  {nfa.names[s]} --{label}--> {nfa.names[t]}")


def export_dot(nfa, tokens=None):
    """DOT text of the NFA. Paste it in https://edotor.net to see the drawing.
    tokens = set of token names to draw (None = all, but it is big)."""
    keep = lambda n: n == "q0" or tokens is None or n.split(".")[0] in tokens
    esc = lambda t: t.replace("\\", "\\\\").replace('"', '\\"')
    out = ["digraph NFA {", "  rankdir=LR;", "  node [shape=circle];"]
    for s, name in enumerate(nfa.names):
        if keep(name):
            shape = "doublecircle" if s in nfa.accept else "circle"
            out.append(f'  "{name}" [shape={shape}];')
    for s, name in enumerate(nfa.names):
        for sym, t in nfa.trans[s]:
            if keep(name) and keep(nfa.names[t]):
                label = "ε" if sym is EPS else esc(sym[0])
                out.append(f'  "{name}" -> "{nfa.names[t]}" [label="{label}"];')
    out.append("}")
    return "\n".join(out)


# ------------------------------------------------------------------
# PART 6: THE LEXICAL ANALYZER (lines, columns, errors, statistics)
# ------------------------------------------------------------------
def lexical_analysis(source_code, nfa, verbose=False):
    tokens, errors = [], []
    line, column, pos = 1, 1, 0

    while pos < len(source_code):
        if verbose:
            print(f"\nstart at position {pos}: {source_code[pos]!r}")
        token_type, end = longest_match(nfa, source_code, pos, verbose)
        lexeme = source_code[pos:end]
        start_line, start_column = line, column      # save start position

        if token_type not in ("COMMENT", "WHITESPACE"):   # ignored
            if token_type in ("INVALID", "INVALID_ID"):   # error
                errors.append(f"Lexical error: {lexeme!r} "
                              f"at line {start_line}, column {start_column}")
            else:
                if token_type == "IDENTIFIER" and lexeme in KEYWORDS:
                    token_type = "KEYWORD"
                if token_type == "NUMBER":
                    token_type = "REAL" if "." in lexeme else "INTEGER"
                tokens.append((token_type, lexeme, start_line))

        # update line / column
        if "\n" in lexeme:
            line += lexeme.count("\n")
            column = len(lexeme.rsplit("\n", 1)[-1]) + 1
        else:
            column += len(lexeme)
        pos = end

    statistics = Counter(t[0] for t in tokens)
    return tokens, errors, statistics


def run(source, nfa, verbose=False):
    tokens, errors, statistics = lexical_analysis(source, nfa, verbose)
    print("\nTOKENS:")
    for t in tokens:
        print(t)
    print("\nLEXICAL ERRORS:")
    for e in errors:
        print(e)
    if not errors:
        print("No lexical errors.")
    print("\nTOKEN STATISTICS:")
    print("Total tokens:", len(tokens))
    for k, v in sorted(statistics.items()):
        print(f"{k}: {v}")


# ------------------------------------------------------------------
# PART 7: MAIN  (tests of the assignment)
# ------------------------------------------------------------------
TESTS = [
    "int x = 12;",
    "float result = 3.14 + value;",
    "if (x >= 10) {\n    x = x - 1;\n}",
    "int 2x = 10;",
    "int x = 10 @ 2;",
]

if __name__ == "__main__":
    nfa = build_nfa()

    print_nfa(nfa)                                    # nodes + transitions

    print("\n=== Example input ===")
    run("int x = 10; // initialize x\nfloat y = 2.5;", nfa)

    for i, src in enumerate(TESTS, 1):
        print(f"\n=== Test {i}: {src!r} ===")
        run(src, nfa)

    print("\n=== TRACE of Test 4 (active nodes after each character) ===")
    run("int 2x = 10;", nfa, verbose=True)

    print("\n--- DOT FOR THE DRAWING (paste in edotor.net) ---")
    print(export_dot(nfa, {"NUMBER", "INVALID_ID"}))   # use None for all
