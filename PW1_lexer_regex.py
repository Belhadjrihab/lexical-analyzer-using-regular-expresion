"""
PW1 - Lexical analyzer using regular expressions
Run:  python PW1_lexer_regex.py
"""
import re
from collections import Counter

KEYWORDS = {"if", "else", "while", "int", "float"}

# The ORDER matters: Python takes the first alternative that matches.
TOKEN_SPECIFICATION = [
    ("COMMENT",    r"//[^\n]*"),                    # before OPERATOR (// vs /)
    ("INVALID_ID", r"\d+[A-Za-z_][A-Za-z0-9_]*"),   # before NUMBER (ex: 2x)
    ("NUMBER",     r"\d+(\.\d+)?"),
    ("IDENTIFIER", r"[A-Za-z_][A-Za-z0-9_]*"),
    ("OPERATOR",   r"==|!=|<=|>=|[+\-*/<>]"),
    ("ASSIGNMENT", r"="),
    ("SEPARATOR",  r"[;,(){}]"),
    ("WHITESPACE", r"\s+"),
    ("INVALID",    r"."),                           # catch-all, always last
]


def lexical_analysis(source_code):
    tokens = []
    errors = []

    pattern = "|".join(
        f"(?P<{name}>{regex})"
        for name, regex in TOKEN_SPECIFICATION
    )

    line = 1
    column = 1

    for match in re.finditer(pattern, source_code):
        token_type = match.lastgroup
        lexeme = match.group()

        # Save the starting position of this match
        start_line = line
        start_column = column

        # Ignore comments and whitespace
        if token_type not in ("COMMENT", "WHITESPACE"):

            if token_type in ("INVALID", "INVALID_ID"):
                errors.append(
                    f"Lexical error: {lexeme!r} "
                    f"at line {start_line}, column {start_column}"
                )
            else:
                # Classify keywords
                if token_type == "IDENTIFIER" and lexeme in KEYWORDS:
                    token_type = "KEYWORD"

                # Distinguish integer and real numbers
                if token_type == "NUMBER":
                    token_type = "REAL" if "." in lexeme else "INTEGER"

                # Store token type, lexeme, and line number
                tokens.append((token_type, lexeme, start_line))

        # Update line and column positions
        if "\n" in lexeme:
            line += lexeme.count("\n")
            column = len(lexeme.rsplit("\n", 1)[-1]) + 1
        else:
            column += len(lexeme)

    # Count tokens of each type
    statistics = Counter(token[0] for token in tokens)

    return tokens, errors, statistics


def run(source):
    tokens, errors, statistics = lexical_analysis(source)

    print("TOKENS:")
    for token in tokens:
        print(token)

    print("\nLEXICAL ERRORS:")
    if errors:
        for error in errors:
            print(error)
    else:
        print("No lexical errors.")

    print("\nTOKEN STATISTICS:")
    print("Total tokens:", len(tokens))
    for token_type, count in sorted(statistics.items()):
        print(f"{token_type}: {count}")


TESTS = [
    "int x = 12;",
    "float result = 3.14 + value;",
    "if (x >= 10) {\n    x = x - 1;\n}",
    "int 2x = 10;",
    "int x = 10 @ 2;",
]

if __name__ == "__main__":
    # Example input of the assignment (comment + line numbers)
    print("=== Example input ===")
    run("int x = 10; // initialize x\nfloat y = 2.5;")

    for i, src in enumerate(TESTS, 1):
        print(f"\n=== Test {i}: {src!r} ===")
        run(src)
