"""
errors.py - Exceções do compilador.
"""


class CompilerError(Exception):
    """Base dos erros de compilação."""

    kind = "Erro"

    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def __str__(self):
        return f"{self.kind} (linha {self.line}, coluna {self.column}): {self.message}"


class LexicalError(CompilerError):
    """
    Caractere inválido, string não terminada, comentário de bloco não 
    terminado, número malformado...
    """
    kind = "Erro léxico"


class SyntacticError(CompilerError):
    """
    Fluxo de tokens que não obedece à gramática EBNF.
    """
    kind = "Erro sintático"

class SemanticError(CompilerError):
    """
    Violação de regra de contexto: variável não declarada, declaração
    duplicada, tipos incompatíveis...
    """

    kind = "Erro semântico"

class CodeGenerationError(CompilerError):
    """
    Violação de regra de contexto: variável não declarada, declaração
    duplicada, tipos incompatíveis...
    """

    kind = "Erro de geração"