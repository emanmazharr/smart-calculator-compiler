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

    py calc.py

## Screenshots

### 1. Calculator and Result
![Result](screenshots/result.png)

The main window. The left panel has the expression input, a live answer display, example buttons and a scientific keypad. The right panel shows the **phase tracker** at the top (Lexer, Parser, Semantic, Optimizer, CodeGen, VM). Each circle turns green with a tick when that compiler phase succeeds. The **Result** tab keeps a history of every calculation.

### 2. Visual Abstract Syntax Tree
![AST](screenshots/ast.png)

The **AST** tab draws the parse tree of the expression, shown both **before** and **after** optimization. Operators, numbers, variables and function calls each have their own colour. It shows how the parser applies operator precedence, and how the optimizer folds constant sub-expressions into single values.

### 3. Error Detection
![Error](screenshots/error.png)

When the input is invalid, the failing phase turns **red** with a cross, and the later phases stay inactive. The Result tab shows the error type, a clear message, and a `^` marker under the exact column where the problem is. The example shown is a **parser error** caused by a misplaced operator.

## Author
Eman Mazhar
