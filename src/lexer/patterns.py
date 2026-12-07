"""
Padrões (expressões regulares) de identificadores e literais.

Também contém classify_word(), que decide se uma palavra lida é
palavra reservada ou identificador.
"""

import re
from src.lexer.token_types import KEYWORDS, TokenType


# ---------------------------------------------------------------------------
# IDENTIFICADORES E LITERAIS
#
# Identificador : letra ou '_' seguido de letras, dígitos ou '_' (ASCII).
# Inteiro       : um ou mais dígitos                      -> 42
# Real          : dígitos '.' dígitos (ambos os lados)    -> 3.14   ('3.' e '.5' NÃO são válidos)
# Texto         : entre aspas duplas, sem quebra de linha -> "ola"  (aceita \" \\ \n \t)
#
# Ordem de tentativa no lexer (maximal munch):
#   MALFORMED_NUMBER_RE -> REAL_RE -> INT_RE   (número malformado vem primeiro!)
# ---------------------------------------------------------------------------

IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
REAL_RE = re.compile(r"[0-9]+\.[0-9]+")
INT_RE = re.compile(r"[0-9]+")
STRING_RE = re.compile(r'"(?:[^"\\\n]|\\.)*"')

# Número colado em letras/underscore: 2abc, 3.5x, 10_a  -> erro léxico
# ("identificador malformado": identificador não pode começar com dígito)
MALFORMED_NUMBER_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?[A-Za-z_][A-Za-z0-9_]*")

# Sequências de escape aceitas dentro de texto
ESCAPES = {'"': '"', "\\": "\\", "n": "\n", "t": "\t"}

# Espaços em branco e comentários - São ignorados
WHITESPACE_RE = re.compile(r"[ \t\r\n]+")                # espaços em branco
LINE_COMMENT_RE = re.compile(r"//[^\n]*")                # linha de comentário
BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)   # bloco de comentários - non-greedy: para no 1º '*/'

# Palavra reservada ou identificador? (case-insensitive)
def classify_word(lexeme: str) -> TokenType:
    return KEYWORDS.get(lexeme.lower(), TokenType.IDENT)