"""
codegen.py - Gerador de código C (fase de Síntese - tradução dirigida por sintaxe).

Percorre a AST JÁ ANALISADA pelo SemanticAnalyzer (NodeVisitor) e produz um
programa C completo, indentado e pronto para compilar:

    gcc -o programa programa.c

Cada nó da AST sabe se traduzir:
  - os visit_* de COMANDOS emitem linhas de C;
  - os visit_* de EXPRESSÕES devolvem o trecho de C (string) da expressão.

Pré-condição: o analisador semântico já rodou, pois o gerador usa
Expression.resolved_type (para escolher %d/%f/%s, decidir casts etc.).

Mapeamento de tipos
-------------------
  inteiro   -> int
  real      -> double
  logico    -> bool            (<stdbool.h>)
  caractere -> char[TAM_TEXTO]  (texto de tamanho fixo)

Decisões de tradução
--------------------
  - Toda variável é inicializada (0, 0.0, false, ""): comportamento
    determinístico mesmo se o programa usar a variável antes de atribuí-la.
  - '/' é sempre divisão REAL: com dois inteiros gera '(double) a / b'.
  - Atribuir real a inteiro TRUNCA, com cast explícito: 'n = (int) x;'.
  - 'escreva' NÃO acrescenta quebra de linha (use "\\n" no texto);
    reais são impressos com %.15g (7.5 -> 7.5, 8.0 -> 8).
  - 'para i de a ate b' é inclusivo e avalia o limite UMA vez, no início.
  - Parênteses só são emitidos quando a precedência do C exige.
  - Identificadores que colidem com palavras reservadas do C ganham o
    prefixo 'pt_' (ex.: 'int' -> 'pt_int').

Linha de comando:
    python codegen.py programa.alg [-o programa.c]
"""

import argparse
import sys
from pathlib import Path

from src.parser.ast_nodes import (
    NodeVisitor, PortugolType as P, Literal, BinaryOp, UnaryOp, VarDeclaration,
    Program, walk,
)
from src.errors import SyntacticError
from src.lexer.token_types import TokenType as T

# ---------------------------------------------------------------------------
# Tabelas de tradução
# ---------------------------------------------------------------------------
INDENT = "    "
REAL_FORMAT = "%.15g"            # formato do printf para reais
DEFAULT_TEXT_SIZE = 256          # tamanho mínimo do buffer de texto (bytes)

C_TYPES = {P.INTEIRO: "int", P.REAL: "double", P.LOGICO: "bool", P.CARACTERE: "char"}
INITIAL_VALUES = {P.INTEIRO: "0", P.REAL: "0.0", P.LOGICO: "false", P.CARACTERE: '""'}
PRINTF_FORMATS = {P.INTEIRO: "%d", P.REAL: REAL_FORMAT, P.CARACTERE: "%s"}
SCANF_FORMATS = {P.INTEIRO: "%d", P.REAL: "%lf"}

C_OPERATORS = {
    T.PLUS: "+", T.MINUS: "-", T.MULT: "*", T.DIV: "/",
    T.GT: ">", T.LT: "<", T.GE: ">=", T.LE: "<=", T.EQ: "==", T.NE: "!=",
    T.E: "&&", T.OU: "||",
}

# Precedência dos operadores em C (maior = liga mais forte)
OR_PREC, AND_PREC = 4, 5
PRECEDENCE = {
    T.OU: OR_PREC, T.E: AND_PREC,
    T.EQ: 9, T.NE: 9,
    T.GT: 10, T.LT: 10, T.GE: 10, T.LE: 10,
    T.PLUS: 12, T.MINUS: 12,
    T.MULT: 13, T.DIV: 13,
}
UNARY_PREC = 14                  # - + ! e casts
ATOM_PREC = 16                   # literais e identificadores

# Palavras que não podem ser nomes de variável em C (ou que o código gerado usa)
C_RESERVED = {
    "auto", "break", "case", "char", "const", "continue", "default", "do",
    "double", "else", "enum", "extern", "float", "for", "goto", "if", "inline",
    "int", "long", "register", "restrict", "return", "short", "signed",
    "sizeof", "static", "struct", "switch", "typedef", "union", "unsigned",
    "void", "volatile", "while", "bool", "true", "false",
    "main", "printf", "scanf", "strcpy", "strcmp", "ler_logico",
}

# Função auxiliar emitida só quando o programa lê uma variável 'logico'
LER_LOGICO = """\
/* Le "verdadeiro" ou "falso" da entrada padrao. */
static bool ler_logico(void)
{
    char palavra[32];

    scanf(" %31s", palavra);
    return strcmp(palavra, "verdadeiro") == 0;
}
"""


def c_name(name: str) -> str:
    """Nome da variável em C (evita colisão com palavras reservadas)."""
    return f"pt_{name}" if name in C_RESERVED or name.startswith("__") else name


def c_string(text: str) -> str:
    """Literal de texto C (com aspas) a partir do valor já decodificado."""
    out = []
    for ch in text:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\r":
            out.append("\\r")
        elif ord(ch) < 32 or ord(ch) == 127:
            out.append(f"\\{ord(ch):03o}")
        else:
            out.append(ch)
    # '??/' etc. seriam trigramas em C estrito: separa os pontos de interrogação
    return '"' + "".join(out).replace("??", "?\\?") + '"'


# ---------------------------------------------------------------------------
# Gerador
# ---------------------------------------------------------------------------
class CodeGenerator(NodeVisitor):
    def __init__(self):
        self._reset()

    def _reset(self):
        self.lines: list[str] = []
        self.level = 0
        self.text_size = DEFAULT_TEXT_SIZE
        self.used_names: set[str] = set()
        self.needs_string_h = False
        self.needs_ler_logico = False
        self.temp_count = 0

    # ------------------------------------------------------------------
    # Ponto de entrada
    # ------------------------------------------------------------------
    def generate(self, program: Program) -> str:
        """Devolve o código C completo do programa (str)."""
        self._reset()
        nodes = list(walk(program))

        for node in nodes:
            if getattr(node, "resolved_type", 0) is None:
                raise RuntimeError("a AST não foi analisada: execute "
                                   "SemanticAnalyzer.analyze() antes de gerar código")

        longest = max((len(n.value.encode("utf-8")) + 1 for n in nodes
                       if isinstance(n, Literal) and n.type is P.CARACTERE), default=0)
        self.text_size = max(DEFAULT_TEXT_SIZE, longest)
        self.used_names = {d.name for d in program.declarations}

        uses_bool = any(isinstance(n, (Literal, VarDeclaration)) and n.type is P.LOGICO
                        for n in nodes)
        has_text_vars = any(d.type is P.CARACTERE for d in program.declarations)

        self.visit(program)                       # preenche self.lines (a função main)

        header = [
            "/* Codigo gerado automaticamente pelo compilador Portugol -> C.",
            f" * Algoritmo: {program.name.replace('*/', '* /')}",
            " */",
            "#include <stdio.h>",
        ]
        if uses_bool:
            header.append("#include <stdbool.h>")
        if self.needs_string_h:
            header.append("#include <string.h>")
        if has_text_vars:
            header += ["", f"#define TAM_TEXTO {self.text_size}"]
        header.append("")
        if self.needs_ler_logico:
            header += LER_LOGICO.splitlines() + [""]

        return "\n".join(header + self.lines) + "\n"

    # ------------------------------------------------------------------
    # Utilitários
    # ------------------------------------------------------------------
    def _emit(self, text: str = ""):
        self.lines.append(f"{INDENT * self.level}{text}" if text else "")

    def _block(self, statements):
        """Emite os comandos de um bloco com um nível a mais de indentação."""
        self.level += 1
        for stmt in statements:
            self.visit(stmt)
        self.level -= 1

    def _fresh(self, base: str) -> str:
        """Nome de variável temporária que não colide com as do programa."""
        while True:
            self.temp_count += 1
            name = f"{base}_{self.temp_count}"
            if name not in self.used_names:
                self.used_names.add(name)
                return name

    @staticmethod
    def _prec(node) -> int:
        if isinstance(node, BinaryOp):
            return PRECEDENCE[node.op]
        if isinstance(node, UnaryOp):
            return UNARY_PREC
        return ATOM_PREC

    def _operand(self, node, min_prec: int) -> str:
        """Código do operando, entre parênteses se a precedência exigir."""
        code = self.visit(node)
        return f"({code})" if self._prec(node) < min_prec else code

    # ------------------------------------------------------------------
    # Programa e declarações
    # ------------------------------------------------------------------
    def visit_Program(self, node):
        self._emit("int main(void)")
        self._emit("{")
        self.level += 1
        for decl in node.declarations:
            self.visit(decl)
        if node.declarations:
            self._emit()
        for stmt in node.body:
            self.visit(stmt)
        if node.body:
            self._emit()
        self._emit("return 0;")
        self.level -= 1
        self._emit("}")

    def visit_VarDeclaration(self, node):
        name = c_name(node.name)
        if node.type is P.CARACTERE:
            self._emit(f'char {name}[TAM_TEXTO] = "";')
        else:
            self._emit(f"{C_TYPES[node.type]} {name} = {INITIAL_VALUES[node.type]};")

    # ------------------------------------------------------------------
    # Comandos
    # ------------------------------------------------------------------
    def visit_Assign(self, node):
        target = self.visit(node.target)
        target_t, value_t = node.target.resolved_type, node.value.resolved_type

        if target_t is P.CARACTERE:
            self.needs_string_h = True
            self._emit(f"strcpy({target}, {self.visit(node.value)});")
        elif target_t is P.INTEIRO and value_t is P.REAL:
            # real -> inteiro: truncamento explícito
            self._emit(f"{target} = (int) {self._operand(node.value, UNARY_PREC)};")
        else:
            self._emit(f"{target} = {self.visit(node.value)};")

    def visit_Read(self, node):
        target = self.visit(node.target)
        t = node.target.resolved_type
        if t is P.CARACTERE:
            self._emit(f'scanf(" %{self.text_size - 1}[^\\n]", {target});')
        elif t is P.LOGICO:
            self.needs_string_h = self.needs_ler_logico = True
            self._emit(f"{target} = ler_logico();")
        else:
            self._emit(f'scanf("{SCANF_FORMATS[t]}", &{target});')

    def visit_Write(self, node):
        fmt, args = [], []
        for arg in node.args:
            t = arg.resolved_type
            if isinstance(arg, Literal) and t is P.CARACTERE:
                # texto literal vai direto para a string de formato
                fmt.append(c_string(arg.value)[1:-1].replace("%", "%%"))
            elif t is P.LOGICO:
                fmt.append("%s")
                args.append(f'{self.visit(arg)} ? "verdadeiro" : "falso"')
            else:
                fmt.append(PRINTF_FORMATS[t])
                args.append(self.visit(arg))
        call = ", ".join([f'"{"".join(fmt)}"'] + args)
        self._emit(f"printf({call});")

    def visit_If(self, node):
        self._emit(f"if ({self.visit(node.condition)}) {{")
        self._block(node.then_body)
        if node.else_body:
            self._emit("} else {")
            self._block(node.else_body)
        self._emit("}")

    def visit_While(self, node):
        self._emit(f"while ({self.visit(node.condition)}) {{")
        self._block(node.body)
        self._emit("}")

    def visit_For(self, node):
        var = self.visit(node.var)
        start = self.visit(node.start)

        # O limite é avaliado uma única vez: se não é constante, vai para uma
        # variável temporária dentro de um bloco próprio.
        scoped = not isinstance(node.end, Literal)
        if scoped:
            limit = self._fresh("fim_para")
            self._emit("{")
            self.level += 1
            self._emit(f"int {limit} = {self.visit(node.end)};")
        else:
            limit = self.visit(node.end)

        self._emit(f"for ({var} = {start}; {var} <= {limit}; {var}++) {{")
        self._block(node.body)
        self._emit("}")

        if scoped:
            self.level -= 1
            self._emit("}")

    # ------------------------------------------------------------------
    # Expressões: cada visit_* devolve o código C da expressão
    # ------------------------------------------------------------------
    def visit_Literal(self, node):
        if node.type is P.CARACTERE:
            return c_string(node.value)
        if node.type is P.LOGICO:
            return "true" if node.value else "false"
        return repr(node.value)                  # int ou float ('2.0', '0.5', '1e-05')

    def visit_Identifier(self, node):
        return c_name(node.name)

    def visit_UnaryOp(self, node):
        operand = self._operand(node.operand, UNARY_PREC)
        if node.op is T.NAO:
            return "!" + operand
        sign = "-" if node.op is T.MINUS else "+"
        if operand[0] in "+-":                   # evita '--x' / '++x'
            operand = f"({operand})"
        return sign + operand

    def visit_BinaryOp(self, node):
        op, left, right = node.op, node.left, node.right
        prec = PRECEDENCE[op]

        # comparação de textos: strcmp
        if op in (T.EQ, T.NE) and left.resolved_type is P.CARACTERE:
            self.needs_string_h = True
            comparison = "==" if op is T.EQ else "!="
            return f"strcmp({self.visit(left)}, {self.visit(right)}) {comparison} 0"

        # divisão: sempre real. Com dois inteiros o C faria divisão inteira.
        if op is T.DIV and left.resolved_type is P.INTEIRO and right.resolved_type is P.INTEIRO:
            return f"(double) {self._operand(left, UNARY_PREC)} / {self._operand(right, prec + 1)}"

        left_code = self._operand(left, prec)
        right_code = self._operand(right, prec + 1)     # associatividade à esquerda

        # 'a && b' dentro de '||': parênteses por clareza (evita aviso -Wparentheses)
        if op is T.OU:
            if isinstance(left, BinaryOp) and left.op is T.E:
                left_code = f"({left_code})"
            if isinstance(right, BinaryOp) and right.op is T.E:
                right_code = f"({right_code})"

        return f"{left_code} {C_OPERATORS[op]} {right_code}"


# ---------------------------------------------------------------------------
# Execução direta: python codegen.py programa.alg [-o programa.c]
# ---------------------------------------------------------------------------
def main():
    from lexer import Lexer
    from parser import Parser
    from semantic import SemanticAnalyzer

    padrao = Path(__file__).parent / "examples" / "calcula_media_turma.alg"
    cli = argparse.ArgumentParser(description="Compilador Portugol -> C")
    cli.add_argument("arquivo", nargs="?", type=Path, default=padrao,
                     help="arquivo-fonte Portugol (.alg)")
    cli.add_argument("-o", "--output", type=Path,
                     help="arquivo C de saída (padrão: imprime na tela)")
    args = cli.parse_args()

    try:
        codigo = args.arquivo.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        sys.exit(f"arquivo não encontrado: {args.arquivo}")

    # 1) análise léxica
    lexer = Lexer(codigo)
    tokens = lexer.tokenize()
    if lexer.errors:
        for err in lexer.errors:
            print(err, file=sys.stderr)
        sys.exit(1)

    # 2) análise sintática
    try:
        programa = Parser(tokens).parse()
    except SyntacticError as err:
        print(err, file=sys.stderr)
        sys.exit(1)

    # 3) análise semântica
    errors = SemanticAnalyzer().analyze(programa)
    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        sys.exit(1)

    # 4) geração de código
    c_code = CodeGenerator().generate(programa)
    if args.output:
        args.output.write_text(c_code, encoding="utf-8")
        print(f"Código C gerado em: {args.output}")
    else:
        print(c_code, end="")


if __name__ == "__main__":
    main()
