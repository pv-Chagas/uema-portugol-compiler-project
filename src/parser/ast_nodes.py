"""
ast_nodes.py - Nós da Árvore Sintática Abstrata (AST) do Portugol.

O Parser constrói esta árvore; o Analisador Semântico e o Gerador de Código
a percorrem usando NodeVisitor.

Hierarquia:
    Node
    ├── Program, VarDeclaration
    ├── Statement  : Assign, Read, Write, If, While, For
    └── Expression : Literal, Identifier, UnaryOp, BinaryOp

Todo nó guarda line/column (para mensagens de erro semântico). Esses dois
campos NÃO entram na comparação (==) nem no repr: assim, dois nós com a mesma
estrutura são iguais mesmo vindos de posições diferentes (útil nos testes).
"""

from dataclasses import dataclass, field, fields
from enum import Enum

from src.lexer.token_types import TokenType


class PortugolType(Enum):
    """Tipos primitivos da linguagem (usados em declarações e literais)."""
    INTEIRO = "inteiro"
    REAL = "real"
    CARACTERE = "caractere"
    LOGICO = "logico"


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------
@dataclass
class Node:
    line: int = field(default=0, kw_only=True, compare=False, repr=False)
    column: int = field(default=0, kw_only=True, compare=False, repr=False)


@dataclass
class Statement(Node):
    """Comando (não produz valor)."""


@dataclass
class Expression(Node):
    """Expressão (produz valor).

    resolved_type é preenchido pelo Analisador Semântico (None antes disso) e
    consumido pelo Gerador de Código (ex.: escolher %d/%f/%s no printf do C).
    """
    resolved_type: "PortugolType | None" = field(
        default=None, kw_only=True, compare=False, repr=False)


# ---------------------------------------------------------------------------
# Expressões
# ---------------------------------------------------------------------------
@dataclass
class Literal(Expression):
    value: object              # int, float, str ou bool
    type: PortugolType         # tipo do literal, já conhecido pelo parser


@dataclass
class Identifier(Expression):
    name: str                  # normalizado em minúsculo (Portugol é case-insensitive)


@dataclass
class UnaryOp(Expression):
    op: TokenType              # MINUS, PLUS ou NAO
    operand: Expression


@dataclass
class BinaryOp(Expression):
    op: TokenType              # PLUS, MINUS, MULT, DIV, GT, LT, GE, LE, EQ, NE, E, OU
    left: Expression
    right: Expression


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------
@dataclass
class Assign(Statement):
    target: Identifier
    value: Expression


@dataclass
class Read(Statement):
    target: Identifier


@dataclass
class Write(Statement):
    args: list[Expression]


@dataclass
class If(Statement):
    condition: Expression
    then_body: list[Statement]
    else_body: list[Statement] = field(default_factory=list)   # vazio se não há 'senao'


@dataclass
class While(Statement):
    condition: Expression
    body: list[Statement]


@dataclass
class For(Statement):
    var: Identifier
    start: Expression
    end: Expression
    body: list[Statement]


# ---------------------------------------------------------------------------
# Programa
# ---------------------------------------------------------------------------
@dataclass
class VarDeclaration(Node):
    """Declaração de UMA variável. 'a, b: inteiro' vira dois VarDeclaration."""
    name: str
    type: PortugolType


@dataclass
class Program(Node):
    name: str
    declarations: list[VarDeclaration]
    body: list[Statement]


# ---------------------------------------------------------------------------
# Visitor: base para o analisador semântico e o gerador de código
# ---------------------------------------------------------------------------
class NodeVisitor:
    """Despacha visit(no) para o método visit_<NomeDaClasse>(no)."""

    def visit(self, node: Node):
        method = getattr(self, f"visit_{type(node).__name__}", self.generic_visit)
        return method(node)

    def generic_visit(self, node: Node):
        raise NotImplementedError(
            f"{type(self).__name__} não implementa visit_{type(node).__name__}"
        )


# ---------------------------------------------------------------------------
# Percurso genérico
# ---------------------------------------------------------------------------
def walk(node: Node):
    """Gera `node` e todos os seus descendentes (pré-ordem)."""
    yield node
    for f in fields(node):
        value = getattr(node, f.name)
        if isinstance(value, Node):
            yield from walk(value)
        elif isinstance(value, list):
            for child in value:
                if isinstance(child, Node):
                    yield from walk(child)


# ---------------------------------------------------------------------------
# Impressão da árvore (depuração, demonstração e figuras do artigo)
# ---------------------------------------------------------------------------
def _fmt(value) -> str:
    if isinstance(value, (PortugolType, TokenType)):
        return value.name if isinstance(value, TokenType) else value.value
    return repr(value)


def format_tree(node: Node, level: int = 0) -> str:
    pad = "  " * level
    own = [f for f in fields(node) if f.name not in ("line", "column")]

    scalars = [
        f"{f.name}={_fmt(getattr(node, f.name))}"
        for f in own
        if not isinstance(getattr(node, f.name), (Node, list))
        and not (f.name == "resolved_type" and getattr(node, f.name) is None)
    ]
    lines = [f"{pad}{type(node).__name__}" + (" " + " ".join(scalars) if scalars else "")]

    for f in own:
        value = getattr(node, f.name)
        if isinstance(value, Node):
            lines.append(f"{pad}  {f.name}:")
            lines.append(format_tree(value, level + 2))
        elif isinstance(value, list):
            if not value:
                lines.append(f"{pad}  {f.name}: []")
            else:
                lines.append(f"{pad}  {f.name}:")
                lines.extend(format_tree(child, level + 2) for child in value)
    return "\n".join(lines)
