"""
lexicon_analyser.py - Analisador léxico do Portugol.

Transforma o texto-fonte em uma lista de Token. Erros léxicos NÃO interrompem
a análise: são acumulados em Lexer.errors (com linha e coluna) e o lexer
continua, para reportar o maior número possível de erros de uma só vez.
"""

import sys
from pathlib import Path

# (REDUNDANTE) Retona a pasta raiz do projeto, caso não execute via terminal
ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from src.errors import LexicalError
from src.lexer.ignorable import skip_ignorable, advance_position
from src.lexer.patterns import (
    IDENT_RE, REAL_RE, INT_RE, STRING_RE, MALFORMED_NUMBER_RE,
    ESCAPES, classify_word,
)
from src.lexer.token_class import Token
from src.lexer.token_types import TokenType, OPERATORS, OPERATORS_BY_LENGTH, DELIMITERS

DIGITS = "0123456789"


# ----------------------------------------------------------------------
# Construção do Analisador Léxico
# ----------------------------------------------------------------------

class Lexer:
    def __init__(self, source: str):
        self.source = source
        self._reset()

    @classmethod
    def from_file(cls, path):
        return cls(Path(path).read_text(encoding="utf-8"))

    def _reset(self):
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: list[Token] = []
        self.errors: list[LexicalError] = []

    # ------------------------------------------------------------------
    # Laço principal
    # ------------------------------------------------------------------
    def tokenize(self) -> list[Token]:
        self._reset()
        while True:
            try:
                self.pos, self.line, self.column = skip_ignorable(
                    self.source, self.pos, self.line, self.column
                )
            except LexicalError as e:      # '/*' sem '*/': resto do arquivo é comentário
                self.errors.append(e)
                break
            if self.pos >= len(self.source):
                break
            self._next_token()

        self.tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return self.tokens

    def _next_token(self):
        ch = self.source[self.pos]

        if ch.isascii() and (ch.isalpha() or ch == "_"):
            self._word()
        elif ch in DIGITS:
            self._number()
        elif ch == '"':
            self._string()
        elif self._operator():
            pass
        elif ch in DELIMITERS:
            self._emit(DELIMITERS[ch], ch)
        else:
            hint = ""
            if ch.isalpha():
                hint = " (identificadores aceitam apenas letras ASCII, dígitos e '_')"
            self._error(f"caractere inválido {ch!r}{hint}")
            self._consume(ch)

    # ===========================================
    # Reconhecedores - Reconhece os símbolos
    # ===========================================
    def _word(self):
        """Palavra reservada ou identificador."""
        lexeme = IDENT_RE.match(self.source, self.pos).group()
        ttype = classify_word(lexeme)

        if ttype is TokenType.VERDADEIRO:
            value = True
        elif ttype is TokenType.FALSO:
            value = False
        elif ttype is TokenType.IDENT:
            value = lexeme.lower()          # Portugol é case-insensitive
        else:
            value = None
        self._emit(ttype, lexeme, value)

    def _number(self):
        """Inteiro, real ou número malformado (ex.: 2abc, 3.5x)."""
        if (m := MALFORMED_NUMBER_RE.match(self.source, self.pos)):
            lexeme = m.group()
            if "." in lexeme:
                self._error(f"número malformado '{lexeme}'")
            else:
                self._error(f"identificador malformado '{lexeme}' (não pode começar com dígito)")
            self._consume(lexeme)
        elif (m := REAL_RE.match(self.source, self.pos)):
            self._emit(TokenType.REAL_LIT, m.group(), float(m.group()))
        else:
            m = INT_RE.match(self.source, self.pos)
            self._emit(TokenType.INT_LIT, m.group(), int(m.group()))

    def _string(self):
        """Texto entre aspas duplas, com escapes."""
        m = STRING_RE.match(self.source, self.pos)
        if m is None:
            self._error("texto não terminado (faltou fechar as aspas)")
            end = self.source.find("\n", self.pos)
            end = len(self.source) if end == -1 else end
            self._consume(self.source[self.pos:end])   # descarta o resto da linha
            return

        lexeme = m.group()
        inner = lexeme[1:-1]
        out, i = [], 0
        while i < len(inner):
            c = inner[i]
            if c == "\\":
                nxt = inner[i + 1]                      # STRING_RE garante que existe
                if nxt in ESCAPES:
                    out.append(ESCAPES[nxt])
                else:
                    # coluna do '\': aspas de abertura (1) + índice dentro do texto
                    self._error(f"sequência de escape inválida '\\{nxt}'",
                                column=self.column + 1 + i)
                    out.append(c + nxt)
                i += 2
            else:
                out.append(c)
                i += 1
        self._emit(TokenType.STRING_LIT, lexeme, "".join(out))

    def _operator(self) -> bool:
        """Tenta casar um operador; maior lexema primeiro (maximal munch)."""
        for op in OPERATORS_BY_LENGTH:
            if self.source.startswith(op, self.pos):
                self._emit(OPERATORS[op], op)
                return True
        return False

    # =================
    # Utilitários
    # =================
    def _consume(self, text: str):
        self.pos += len(text)
        self.line, self.column = advance_position(text, self.line, self.column)

    def _emit(self, ttype: TokenType, lexeme: str, value=None):
        self.tokens.append(Token(ttype, lexeme, self.line, self.column, value))
        self._consume(lexeme)

    def _error(self, message: str, column: int | None = None):
        self.errors.append(LexicalError(message, self.line, column or self.column))


# ----------------------------------------------------------------------
# Função Main e Execução
# ----------------------------------------------------------------------

def main():

    padrao = Path(__file__).parent.parent.parent / "examples" / "erro_lexico.alg"
    caminho = Path(sys.argv[1]) if len(sys.argv) > 1 else padrao

    try:
        lexer = Lexer.from_file(caminho)
    except FileNotFoundError:
        sys.exit(f"arquivo não encontrado: {caminho}")

    for tok in lexer.tokenize():
        print(tok)

    if lexer.errors:
        print(f"\n{len(lexer.errors)} erro(s) léxico(s):", file=sys.stderr)
        for err in lexer.errors:
            print(f"  {err}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()