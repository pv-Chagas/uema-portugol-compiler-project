"""
semantic_analyser.py - Analisador semântico do Portugol.

Percorre a AST (NodeVisitor) em duas tarefas:
  1. preencher a Tabela de Símbolos a partir das declarações;
  2. verificar as restrições de contexto que a gramática livre de contexto
     não consegue expressar:
       - variável usada sem declaração
       - declaração duplicada
       - compatibilidade de tipos (atribuições, operadores, condições, 'para')

Também ANOTA cada expressão com seu tipo (Expression.resolved_type), que o
gerador de código usa depois.

Diferente do parser, o analisador SEGUE adiante após um erro e acumula todos
em .errors. Para não gerar erros em cascata, uma expressão com erro tem tipo
desconhecido (None) e as verificações que dependem dela são puladas.
"""

import sys
from pathlib import Path

# (REDUNDANTE) Retona à pasta raiz do projeto, caso não execute via terminal
ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from src.parser.ast_nodes import NodeVisitor, PortugolType as P, Expression, format_tree
from src.errors import SemanticError, SyntacticError
from src.semantic.symbol_table import SymbolTable
from src.lexer.token_types import TokenType as T, OPERATORS, KEYWORDS


NUMERIC = (P.INTEIRO, P.REAL)
ARITH_OPS = (T.PLUS, T.MINUS, T.MULT)
ORDER_OPS = (T.GT, T.LT, T.GE, T.LE)
EQUALITY_OPS = (T.EQ, T.NE)

def _op_text(op: T) -> str:
    """
    Texto do operador no código-fonte (para as mensagens).
    """
    for table in (OPERATORS, KEYWORDS):
        for text, ttype in table.items():
            if ttype is op:
                return text
    return op.name

# ==========================================
# Construção do Analisador Semântico
# ==========================================

class SemanticAnalyzer(NodeVisitor):
    def __init__(self):
        self.symbols = SymbolTable()
        self.errors: list[SemanticError] = []


    # -------- PONTO DE ENTRADA DA ANÁLISE --------
    def analyze(self, program) -> list[SemanticError]:
        self.symbols = SymbolTable()
        self.errors = []
        self.visit(program)
        return self.errors

    # -------- ACUMULADOR DE ERROS E UTILITÁRIOS --------
    def _error(self, node, message: str):
        self.errors.append(SemanticError(message, node.line, node.column))

    def _type_of(self, expr: Expression):
        """
        Visita a expressão, anota resolved_type e devolve o tipo (ou None).
        """
        t = self.visit(expr)
        expr.resolved_type = t
        return t

    @staticmethod
    def _assignable(target: P, value: P) -> bool:
        return target is value or (target in NUMERIC and value in NUMERIC)

    def _check_condition(self, expr: Expression, keyword: str):
        t = self._type_of(expr)
        if t is not None and t is not P.LOGICO:
            self._error(expr, f"a condição do '{keyword}' deve ser lógica, "
                              f"mas a expressão é do tipo {t.value}")


    # -------- PROGRAMA E DECLARAÇÕES DO CÓDIGO --------
    def visit_Program(self, node):
        for decl in node.declarations:
            self.visit(decl)
        for stmt in node.body:
            self.visit(stmt)

    def visit_VarDeclaration(self, node):
        previous = self.symbols.lookup_local(node.name)
        if previous is not None:
            self._error(node, f"variável '{node.name}' já declarada "
                              f"(primeira declaração na linha {previous.line})")
            return
        self.symbols.declare(node.name, node.type, node.line, node.column)


    # -------- COMANDOS --------
    def visit_Assign(self, node):
        target_t = self._type_of(node.target)
        value_t = self._type_of(node.value)
        if target_t is None or value_t is None:
            return                                   # erro já reportado
        if not self._assignable(target_t, value_t):
            self._error(node, f"tipos incompatíveis: não é possível atribuir "
                              f"{value_t.value} à variável '{node.target.name}' "
                              f"do tipo {target_t.value}")

    def visit_Read(self, node):
        self._type_of(node.target)

    def visit_Write(self, node):
        for arg in node.args:
            self._type_of(arg)

    def visit_If(self, node):
        self._check_condition(node.condition, "se")
        for stmt in node.then_body:
            self.visit(stmt)
        for stmt in node.else_body:
            self.visit(stmt)

    def visit_While(self, node):
        self._check_condition(node.condition, "enquanto")
        for stmt in node.body:
            self.visit(stmt)

    def visit_For(self, node):
        var_t = self._type_of(node.var)
        if var_t is not None and var_t is not P.INTEIRO:
            self._error(node.var, f"a variável de controle do 'para' deve ser "
                                  f"inteiro, mas '{node.var.name}' é {var_t.value}")
        for label, bound in (("inicial", node.start), ("final", node.end)):
            t = self._type_of(bound)
            if t is not None and t is not P.INTEIRO:
                self._error(bound, f"o limite {label} do 'para' deve ser inteiro, "
                                   f"mas a expressão é do tipo {t.value}")
        for stmt in node.body:
            self.visit(stmt)


    # Expressões: cada visit_* devolve o tipo da expressão (ou None)
    def visit_Literal(self, node):
        return node.type

    def visit_Identifier(self, node):
        symbol = self.symbols.lookup(node.name)
        if symbol is None:
            self._error(node, f"variável '{node.name}' não declarada")
            return None
        return symbol.type

    def visit_UnaryOp(self, node):
        t = self._type_of(node.operand)
        if node.op is T.NAO:
            if t is not None and t is not P.LOGICO:
                self._error(node, f"o operador 'nao' exige operando lógico, "
                                  f"mas recebeu {t.value}")
            return P.LOGICO
        # '-' ou '+' unário
        if t is None:
            return None
        if t not in NUMERIC:
            self._error(node, f"o operador '{_op_text(node.op)}' unário exige "
                              f"operando numérico, mas recebeu {t.value}")
            return None
        return t

    def visit_BinaryOp(self, node):
        left_t = self._type_of(node.left)
        right_t = self._type_of(node.right)
        known = left_t is not None and right_t is not None
        both_numeric = known and left_t in NUMERIC and right_t in NUMERIC
        sym = _op_text(node.op)

        # --- aritméticos: o resultado depende dos operandos ---
        if node.op in ARITH_OPS or node.op is T.DIV:
            if not known:
                return None
            if not both_numeric:
                self._error(node, f"o operador '{sym}' exige operandos numéricos, "
                                  f"mas recebeu {left_t.value} e {right_t.value}")
                return None
            if node.op is T.DIV or P.REAL in (left_t, right_t):
                return P.REAL
            return P.INTEIRO

        # --- relacionais e lógicos: o resultado é sempre logico ---
        if node.op in ORDER_OPS:
            if known and not both_numeric:
                self._error(node, f"o operador '{sym}' exige operandos numéricos, "
                                  f"mas recebeu {left_t.value} e {right_t.value}")
        elif node.op in EQUALITY_OPS:
            if known and not (both_numeric or left_t is right_t):
                self._error(node, f"não é possível comparar {left_t.value} "
                                  f"com {right_t.value} usando '{sym}'")
        else:  # T.E, T.OU
            if known and not (left_t is P.LOGICO and right_t is P.LOGICO):
                self._error(node, f"o operador '{sym}' exige operandos lógicos, "
                                  f"mas recebeu {left_t.value} e {right_t.value}")
        return P.LOGICO



# ----------------------------------------------------------------------
# Função Main e Execução
# ----------------------------------------------------------------------
def main():

    from src.lexer.lexicon_analyser import Lexer
    from src.parser.syntactic_analyser import Parser

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show_tree = "--tree" in sys.argv
    padrao = Path(__file__).parent.parent.parent / "examples" / "erro_semantico.alg"
    caminho = Path(args[0]) if args else padrao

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

    analyzer = SemanticAnalyzer()
    errors = analyzer.analyze(programa)
    if errors:
        print(f"{len(errors)} erro(s) semântico(s):", file=sys.stderr)
        for err in errors:
            print(f"  {err}", file=sys.stderr)
        sys.exit(1)

    print("Análise semântica concluída sem erros.\n")
    print("Tabela de símbolos:")
    print(analyzer.symbols.format_table())
    if show_tree:
        print("\nÁrvore sintática anotada:")
        print(format_tree(programa))


if __name__ == "__main__":
    main()