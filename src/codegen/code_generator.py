"""
code_generator.py - Gerador de código do Portugol (Fase de Síntese) -> C.

Percorre a AST já validada e anotada pelo Analisador Semântico (NodeVisitor)
e produz um programa C equivalente, indentado e pronto para compilar:

    gcc -Wall -o programa programa.c

É uma Tradução Dirigida por Sintaxe: cada visit_<Nó> traduz o seu nó.
  - Comandos (Statement) ESCREVEM linhas no código gerado.
  - Expressões DEVOLVEM o texto C da expressão.

Mapeamento de tipos (Portugol -> C):
    inteiro   -> int
    real      -> double
    logico    -> bool            (<stdbool.h>)
    caractere -> char[TAM_TEXTO] (texto de tamanho fixo)

O gerador só lê Expression.resolved_type (preenchido pela análise semântica)
para decidir, por exemplo, %d/%lf/%s no printf/scanf, a divisão real e o
strcmp na comparação de textos. Ele NÃO verifica erros de linguagem: isso
já foi feito pelas fases anteriores.
"""

import sys
from pathlib import Path

# (REDUNDANTE) Retona a pasta raiz do projeto, caso não execute via terminal
ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from src.errors import CodeGenerationError, SyntacticError
from src.lexer.token_types import TokenType as T
from src.parser.ast_nodes import (
    NodeVisitor, PortugolType as P, Program, Assign, Read, For, If, While,
    Identifier, UnaryOp, BinaryOp, Expression,
)

# ==========================================
# Constantes da tradução
# ==========================================

INDENT = "    "            # um nível de indentação no código C gerado
TEXT_SIZE = 256            # tamanho (com o '\0') dos textos do tipo caractere
REAL_FORMAT = "%.15g"      # formato do printf para real (use "%.2f" p/ 2 casas)

# Tipo C de cada tipo Portugol (caractere é tratado à parte: char[TAM_TEXTO])
C_TYPES = {P.INTEIRO: "int", P.REAL: "double", P.LOGICO: "bool"}

# Valor inicial: variáveis do Portugol nascem com valor definido (sem lixo)
DEFAULT_VALUES = {P.INTEIRO: "0", P.REAL: "0.0", P.LOGICO: "false"}

# Formato do printf para cada tipo (logico é impresso como verdadeiro/falso)
PRINTF_FORMATS = {P.INTEIRO: "%d", P.REAL: REAL_FORMAT, P.CARACTERE: "%s", P.LOGICO: "%s"}

# Operadores binários e unários: Portugol -> C
BINARY_OPERATORS = {
    T.PLUS: "+", T.MINUS: "-", T.MULT: "*", T.DIV: "/",
    T.GT: ">", T.LT: "<", T.GE: ">=", T.LE: "<=", T.EQ: "==", T.NE: "!=",
    T.E: "&&", T.OU: "||",
}
UNARY_OPERATORS = {T.NAO: "!", T.PLUS: "+", T.MINUS: "-"}

EQUALITY_OPS = (T.EQ, T.NE)

# Precedência dos operadores em C (menor -> maior), usada para decidir onde
# os parênteses são necessários (a AST não guarda os parênteses do código).
PREC_OR, PREC_AND, PREC_EQ, PREC_REL, PREC_ADD, PREC_MUL, PREC_UNARY, PREC_ATOM = range(1, 9)

BINARY_PREC = {
    T.OU: PREC_OR, T.E: PREC_AND,
    T.EQ: PREC_EQ, T.NE: PREC_EQ,
    T.GT: PREC_REL, T.LT: PREC_REL, T.GE: PREC_REL, T.LE: PREC_REL,
    T.PLUS: PREC_ADD, T.MINUS: PREC_ADD,
    T.MULT: PREC_MUL, T.DIV: PREC_MUL,
}

# Palavras que NÃO podem ser nome de variável em C (ou que o código gerado
# usa). Um identificador Portugol válido com um desses nomes é renomeado.
C_RESERVED = {
    "auto", "break", "case", "char", "const", "continue", "default", "do",
    "double", "else", "enum", "extern", "float", "for", "goto", "if",
    "inline", "int", "long", "register", "restrict", "return", "short",
    "signed", "sizeof", "static", "struct", "switch", "typedef", "union",
    "unsigned", "void", "volatile", "while",
    "bool", "true", "false", "main",
    "printf", "scanf", "snprintf", "strcmp", "stdin", "stdout", "stderr",
}


def _prec(node: Expression) -> int:
    """Precedência (em C) do texto gerado para a expressão."""
    if isinstance(node, BinaryOp):
        return BINARY_PREC[node.op]
    if isinstance(node, UnaryOp):
        return PREC_UNARY
    return PREC_ATOM


def _c_escape(text: str) -> str:
    """Escapa o conteúdo de um texto para ficar entre aspas em C."""
    escapes = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t", "\r": "\\r"}
    out = []
    for ch in text:
        if ch in escapes:
            out.append(escapes[ch])
        elif ord(ch) < 32:
            out.append(f"\\{ord(ch):03o}")       # demais caracteres de controle
        else:
            out.append(ch)
    return "".join(out)


def _c_string(text: str) -> str:
    return f'"{_c_escape(text)}"'


def _names_in(expr: Expression) -> set[str]:
    """Nomes das variáveis usadas em uma expressão."""
    if isinstance(expr, Identifier):
        return {expr.name}
    if isinstance(expr, UnaryOp):
        return _names_in(expr.operand)
    if isinstance(expr, BinaryOp):
        return _names_in(expr.left) | _names_in(expr.right)
    return set()


def _assigned_names(body: list) -> set[str]:
    """Nomes das variáveis que um bloco pode modificar (atribuição, leia, para)."""
    names = set()
    for stmt in body:
        if isinstance(stmt, Assign):
            names.add(stmt.target.name)
        elif isinstance(stmt, Read):
            names.add(stmt.target.name)
        elif isinstance(stmt, If):
            names |= _assigned_names(stmt.then_body) | _assigned_names(stmt.else_body)
        elif isinstance(stmt, While):
            names |= _assigned_names(stmt.body)
        elif isinstance(stmt, For):
            names.add(stmt.var.name)
            names |= _assigned_names(stmt.body)
    return names


# ==========================================
# Construção do Gerador de Código
# ==========================================

class CodeGenerator(NodeVisitor):
    def __init__(self, program: Program):
        self.program = program
        self._reset()

    def _reset(self):
        self.lines: list[str] = []
        self.level = 0                       # nível atual de indentação
        self.names: dict[str, str] = {}      # nome Portugol -> nome em C
        self._used: set[str] = set()         # nomes em C já ocupados
        self.needs_bool = False              # precisa de <stdbool.h>
        self.needs_string = False            # precisa de <string.h>
        self.needs_text = False              # precisa de TAM_TEXTO


    # -------- PONTO DE ENTRADA DA GERAÇÃO --------
    def generate(self) -> str:
        self._reset()
        self.visit(self.program)
        return "\n".join(self.lines) + "\n"

    # -------- UTILITÁRIOS --------
    def _line(self, text: str = ""):
        self.lines.append(INDENT * self.level + text if text else "")

    def _block(self, body: list):
        """Gera os comandos de um bloco com um nível a mais de indentação."""
        self.level += 1
        for stmt in body:
            self.visit(stmt)
        self.level -= 1

    def _type(self, expr: Expression) -> P:
        """Tipo anotado pelo Analisador Semântico (obrigatório na geração)."""
        if expr.resolved_type is None:
            raise CodeGenerationError(
                "expressão sem tipo resolvido (execute a análise semântica "
                "antes de gerar o código)", expr.line, expr.column)
        return expr.resolved_type

    def _fresh(self, base: str) -> str:
        """Nome novo em C que não colide com nenhuma variável do programa."""
        n = 1
        while f"{base}_{n}" in self._used:
            n += 1
        name = f"{base}_{n}"
        self._used.add(name)
        return name

    def _build_names(self, declarations: list):
        """Associa cada variável ao seu nome em C, renomeando as que colidem
        com palavras reservadas do C (ex.: 'int', 'main', 'double')."""
        declared = {d.name for d in declarations}
        for name in declared:
            c_name = name
            while c_name in C_RESERVED or (c_name != name and c_name in declared):
                c_name = "v_" + c_name
            self.names[name] = c_name
        self._used = set(self.names.values()) | declared

    def _operand(self, node: Expression, parent_prec: int,
                 parent_op: T | None = None, right: bool = False) -> str:
        """Texto de um operando, com parênteses só quando necessários.

        Parênteses são usados quando a precedência do operando é menor que a do
        pai, no operando direito de mesma precedência (associatividade à
        esquerda) e entre comparações/lógicos de operadores diferentes
        (ex.: '(a > b) && (c < d)'), por clareza e para evitar avisos do gcc.
        """
        text = self.visit(node)
        child_prec = _prec(node)
        wrap = child_prec < parent_prec or (child_prec == parent_prec and right)
        if (not wrap and parent_op is not None and isinstance(node, BinaryOp)
                and child_prec <= PREC_REL and node.op is not parent_op):
            wrap = True
        return f"({text})" if wrap else text


    # -------- PROGRAMA E DECLARAÇÕES --------
    def visit_Program(self, node):
        self._build_names(node.declarations)

        self._line("int main(void) {")
        self.level += 1
        for decl in node.declarations:
            self.visit(decl)
        if node.declarations and node.body:
            self._line()
        for stmt in node.body:
            self.visit(stmt)
        if node.declarations or node.body:
            self._line()
        self._line("return 0;")
        self.level -= 1
        self._line("}")

        # O cabeçalho só é conhecido depois de gerar o corpo
        name = " ".join(node.name.replace("*/", "* /").split())
        header = [f"/* Código gerado automaticamente a partir do algoritmo Portugol \"{name}\". */",
                  "#include <stdio.h>"]
        if self.needs_bool:
            header.append("#include <stdbool.h>")
        if self.needs_string:
            header.append("#include <string.h>")
        if self.needs_text:
            header += ["", f"#define TAM_TEXTO {TEXT_SIZE}"]
        self.lines = header + [""] + self.lines

    def visit_VarDeclaration(self, node):
        name = self.names[node.name]
        if node.type is P.CARACTERE:
            self.needs_text = True
            self._line(f'char {name}[TAM_TEXTO] = "";')
            return
        if node.type is P.LOGICO:
            self.needs_bool = True
        self._line(f"{C_TYPES[node.type]} {name} = {DEFAULT_VALUES[node.type]};")


    # -------- COMANDOS --------
    def visit_Assign(self, node):
        target = self.visit(node.target)
        target_t = self._type(node.target)
        value_t = self._type(node.value)

        if target_t is P.CARACTERE:
            if isinstance(node.value, Identifier) and node.value.name == node.target.name:
                return                                   # 'a <- a' não faz nada
            self._line(f'snprintf({target}, TAM_TEXTO, "%s", {self.visit(node.value)});')
            return

        if target_t is P.INTEIRO and value_t is P.REAL:
            # a análise semântica aceita real -> inteiro: truncamento explícito
            value = f"(int) {self._operand(node.value, PREC_ATOM)}"
        else:
            value = self.visit(node.value)
        self._line(f"{target} = {value};")

    def visit_Read(self, node):
        target = self.visit(node.target)
        ptype = self._type(node.target)

        if ptype is P.INTEIRO:
            self._line(f'scanf("%d", &{target});')
        elif ptype is P.REAL:
            self._line(f'scanf("%lf", &{target});')
        elif ptype is P.CARACTERE:
            # lê a linha inteira (com espaços), sem estourar o buffer
            self._line(f'scanf(" %{TEXT_SIZE - 1}[^\\n]", {target});')
        else:
            # logico: o usuário digita 1 (verdadeiro) ou 0 (falso)
            temp = self._fresh("lido")
            self._line("{")
            self.level += 1
            self._line(f"int {temp} = 0;")
            self._line(f'scanf("%d", &{temp});')
            self._line(f"{target} = ({temp} != 0);")
            self.level -= 1
            self._line("}")

    def visit_Write(self, node):
        fmt, args = [], []
        for arg in node.args:
            ptype = self._type(arg)
            if ptype is P.CARACTERE and not isinstance(arg, Identifier):
                # texto literal: vai direto para a string de formato
                fmt.append(_c_escape(arg.value).replace("%", "%%"))
                continue
            fmt.append(PRINTF_FORMATS[ptype])
            if ptype is P.LOGICO:
                cond = self._operand(arg, PREC_ATOM)
                args.append(f'{cond} ? "verdadeiro" : "falso"')
            else:
                args.append(self.visit(arg))
        call = ", ".join([f'"{"".join(fmt)}"'] + args)
        self._line(f"printf({call});")

    def visit_If(self, node):
        self._emit_if(node, "if")

    def _emit_if(self, node, opening: str):
        self._line(f"{opening} ({self.visit(node.condition)}) {{")
        self._block(node.then_body)
        if len(node.else_body) == 1 and isinstance(node.else_body[0], If):
            self._emit_if(node.else_body[0], "} else if")     # 'senao se' encadeado
            return
        if node.else_body:
            self._line("} else {")
            self._block(node.else_body)
        self._line("}")

    def visit_While(self, node):
        self._line(f"while ({self.visit(node.condition)}) {{")
        self._block(node.body)
        self._line("}")

    def visit_For(self, node):
        var = self.visit(node.var)
        start = self.visit(node.start)
        end = self.visit(node.end)

        # No Portugol o limite final é calculado UMA vez. Em C o teste do 'for'
        # recalcula a cada volta: só guardamos o limite em uma variável se o
        # corpo do laço puder alterar algo de que ele depende.
        if _names_in(node.end) & (_assigned_names(node.body) | {node.var.name}):
            limit = self._fresh("limite")
            self._line(f"{var} = {start};")
            self._line(f"for (int {limit} = {end}; {var} <= {limit}; {var}++) {{")
        else:
            self._line(f"for ({var} = {start}; {var} <= {end}; {var}++) {{")
        self._block(node.body)
        self._line("}")


    # Expressões: cada visit_* devolve o texto C da expressão
    def visit_Literal(self, node):
        if node.type is P.CARACTERE:
            return _c_string(node.value)
        if node.type is P.LOGICO:
            self.needs_bool = True
            return "true" if node.value else "false"
        if node.type is P.REAL:
            return repr(float(node.value))
        return str(node.value)

    def visit_Identifier(self, node):
        return self.names[node.name]

    def visit_UnaryOp(self, node):
        op = UNARY_OPERATORS[node.op]
        operand = self._operand(node.operand, PREC_UNARY)
        if op in "+-" and operand[0] in "+-":
            operand = f"({operand})"                 # evita '--x' / '++x'
        return f"{op}{operand}"

    def visit_BinaryOp(self, node):
        left_t, right_t = self._type(node.left), self._type(node.right)
        prec = BINARY_PREC[node.op]

        # texto == texto: em C, strcmp (== compararia endereços)
        if node.op in EQUALITY_OPS and left_t is P.CARACTERE:
            self.needs_string = True
            return (f"strcmp({self.visit(node.left)}, {self.visit(node.right)}) "
                    f"{BINARY_OPERATORS[node.op]} 0")

        # '/' é sempre real no Portugol: se os dois lados são inteiros, o
        # operando esquerdo é convertido para double (evita a divisão inteira)
        cast = node.op is T.DIV and left_t is P.INTEIRO and right_t is P.INTEIRO
        if cast:
            left = f"(double) {self._operand(node.left, PREC_ATOM)}"
        else:
            left = self._operand(node.left, prec, node.op)
        right = self._operand(node.right, prec, node.op, right=True)
        return f"{left} {BINARY_OPERATORS[node.op]} {right}"


# ----------------------------------------------------------------------
# Função Main e Execução
# ----------------------------------------------------------------------

def main():

    from src.lexer.lexicon_analyser import Lexer
    from src.parser.syntactic_analyser import Parser
    from src.semantic.semantic_analyser import SemanticAnalyzer

    padrao = Path(__file__).parent.parent.parent / "examples" / "exemplo_media.alg"
    caminho = Path(sys.argv[1]) if len(sys.argv) > 1 else padrao

    try:
        codigo = caminho.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        sys.exit(f"arquivo não encontrado: {caminho}")

    lexer = Lexer(codigo)
    tokens = lexer.tokenize()
    if lexer.errors:
        for err in lexer.errors:
            print(err, file=sys.stderr)
        sys.exit(1)

    try:
        programa = Parser(tokens).parse()
    except SyntacticError as err:
        print(err, file=sys.stderr)
        sys.exit(1)

    errors = SemanticAnalyzer().analyze(programa)
    if errors:
        print(f"{len(errors)} erro(s) semântico(s):", file=sys.stderr)
        for err in errors:
            print(f"  {err}", file=sys.stderr)
        sys.exit(1)

    try:
        print(CodeGenerator(programa).generate(), end="")
    except CodeGenerationError as err:
        print(err, file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
