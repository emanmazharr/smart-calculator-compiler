# Smart Calculator Compiler

A compiler for arithmetic expressions with a modern dark GUI, built in Python (Tkinter) as a Compiler Construction semester project.

## Features
- Variables (`x = 5`), constants (`pi`, `e`), previous answer (`ans`)
- Functions: sin, cos, tan, sqrt, abs, log, ln, exp, pow, fact, max, min
- Operators: + - * / % ^ with correct precedence
- Error messages with the exact column and compiler phase
- Optimizer: constant folding, constant propagation, algebraic simplification
- Visual AST tree, token table, three-address code, bytecode and VM trace
- Exports a full compiler report

## Compiler Phases
1. **Lexical analysis**: source text to tokens
2. **Syntax analysis**: recursive descent parser builds the AST
3. **Semantic analysis**: undefined variables, unknown functions, argument counts
4. **Intermediate code**: three-address code
5. **Optimization**: constant folding and simplification
6. **Code generation**: stack-machine bytecode
7. **Execution**: virtual machine

## Grammar
    program   -> statement (';' statement)*
    statement -> ID '=' expr | expr
    expr      -> term (('+' | '-') term)*
    term      -> unary (('*' | '/' | '%') unary)*
    unary     -> ('-' | '+') unary | power
    power     -> primary ('^' unary)?
    primary   -> NUMBER | ID | ID '(' args ')' | '(' expr ')'

## How to Run
Requires Python 3.10+ (Tkinter is included on Windows and macOS).

    python calc.py

## Screenshots
![Result](screenshots/result.png)
![AST](screenshots/ast.png)
![Error](screenshots/error.png)

## Author
Your Name, Roll No., University, Semester
