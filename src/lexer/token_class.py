from dataclasses import dataclass
from src.lexer.token_types import TokenType

# =======================================================
# TOKEN
# Unidade produzida pelo lexer e consumida pelo parser.
# frozen=True -> imutável.
# =======================================================

@dataclass(frozen=True)
class Token:
    type: TokenType      # categoria do token (ex.: TokenType.SE)
    lexeme: str          # texto exato lido do código-fonte (ex.: "se")
    line: int            # linha (começa em 1) - exigida para erros léxicos
    column: int          # coluna (começa em 1) do primeiro caractere
    value: object = None # valor convertido (int/float/bool/str) p/ literais

    def __str__(self):
        extra = f" value={self.value!r}" if self.value is not None else ""
        return f"Token({self.type.name}, {self.lexeme!r}, {self.line}:{self.column}{extra})"