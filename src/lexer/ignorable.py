"""
ignorable.py - Descarta espaços em branco e comentários, mantendo linha/coluna.

O Lexer chama skip_ignorable() antes de ler cada token.
"""

from src.errors import LexicalError
from src.lexer.patterns import WHITESPACE_RE, LINE_COMMENT_RE, BLOCK_COMMENT_RE


# Calcula (linha, coluna) depois de consumir `text`.
def advance_position(text: str, line: int, column: int):
    """
    Cada '\\n' incrementa a linha e volta a coluna para 1; qualquer outro
    caractere (inclusive tab e '\\r') avança uma coluna.
    """
    newlines = text.count("\n")
    if newlines == 0:
        return line, column + len(text)
    return line + newlines, len(text) - text.rfind("\n")


def skip_ignorable(source: str, pos: int, line: int, column: int):
    """Pula espaços e comentários a partir de 'pos'.

    Retorna (pos, line, column) já apontando para o próximo caractere útil
    (ou para o fim do texto). Levanta LexicalError se um comentário de
    bloco for aberto e nunca fechado.
    """
    while pos < len(source):
        if (m := WHITESPACE_RE.match(source, pos)):
            pass
        elif source.startswith("//", pos):
            m = LINE_COMMENT_RE.match(source, pos)
        elif source.startswith("/*", pos):
            m = BLOCK_COMMENT_RE.match(source, pos)
            if m is None:  # abriu '/*' e não achou '*/'
                raise LexicalError("comentário de bloco não terminado", line, column)
        else:
            break  # caractere útil: devolve o controle ao Lexer

        line, column = advance_position(m.group(), line, column)
        pos = m.end()
    return pos, line, column