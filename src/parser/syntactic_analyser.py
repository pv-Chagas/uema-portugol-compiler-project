"""
syntactic_analyser.py - Analisador sintático do Portugol (descendente recursivo, LL(1)).
"""

import sys
from pathlib import Path

# (REDUNDANTE) Retona a pasta raiz do projeto, caso não execute via terminal
ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from src.errors import SyntacticError
from src.lexer.token_class import Token
from src.lexer.token_types import TokenType as T, KEYWORDS, OPERATORS, DELIMITERS

from src.parser.ast_nodes import (
    PortugolType, Program, VarDeclaration, Assign, Read, Write, If, While, For,
    Literal, Identifier, UnaryOp, BinaryOp, format_tree,
)

# Mapeamento dos tipos
TYPE_MAP = {
    T.INTEIRO: PortugolType.INTEIRO,
    T.REAL: PortugolType.REAL,
    T.CARACTERE: PortugolType.CARACTERE,
    T.LOGICO: PortugolType.LOGICO,
}

# Tokens que iniciam um comando
COMMAND_START = (T.IDENT, T.LEIA, T.ESCREVA, T.SE, T.ENQUANTO, T.PARA)

# Operadores Relacionais
REL_OPS = (T.GT, T.LT, T.GE, T.LE, T.EQ, T.NE)

# Nome legível de cada tipo de token, para as mensagens de erro.
def _build_names() -> dict:
    names = {}
    for table in (KEYWORDS, OPERATORS, DELIMITERS):
        for text, ttype in table.items():
            names.setdefault(ttype, f"'{text}'")
    names[T.IDENT] = "um identificador"
    names[T.INT_LIT] = "um número inteiro"
    names[T.REAL_LIT] = "um número real"
    names[T.STRING_LIT] = "um texto"
    names[T.EOF] = "o fim do arquivo"
    return names


NAMES = _build_names()
def _names(types) -> str:
    return " ou ".join(NAMES[t] for t in types)



# ==========================================
# Construção do Analisador Sintático
# ==========================================

class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0


    # -------- NAVEGAÇÃO PELO CÓDIGO --------
    @property
    def current(self) -> Token:
        return self.tokens[self.pos]

    def _advance(self) -> Token:
        """Consome e devolve o token atual (nunca passa do EOF)."""
        tok = self.tokens[self.pos]
        if tok.type is not T.EOF:
            self.pos += 1
        return tok

    def _check(self, *types: T) -> bool:
        return self.current.type in types

    def _match(self, *types: T) -> Token | None:
        """Consome o token atual se for de um dos tipos; senão devolve None."""
        return self._advance() if self._check(*types) else None

    def _expect(self, ttype: T, description: str | None = None) -> Token:
        """Consome um token do tipo esperado ou levanta SyntacticError."""
        if self._check(ttype):
            return self._advance()
        self._error(f"esperado {description or NAMES[ttype]}, encontrado {self._found()}")

    def _found(self) -> str:
        tok = self.current
        return NAMES[T.EOF] if tok.type is T.EOF else f"'{tok.lexeme}'"

    def _error(self, message: str):
        tok = self.current
        raise SyntacticError(message, tok.line, tok.column)


    # -------- Ponto de entrada --------
    def parse(self) -> Program:
        program = self._programa()
        if not self._check(T.EOF):
            self._error(f"esperado o fim do arquivo após 'fimalgoritmo', "
                        f"encontrado {self._found()}")
        return program


    # -------- ESTRUTURA --------
    def _programa(self) -> Program:
        start = self._expect(T.ALGORITMO)
        name = self._expect(T.STRING_LIT, "o nome do algoritmo entre aspas")

        declarations = self._declaracoes() if self._check(T.VAR) else []

        self._expect(T.INICIO)
        body = self._bloco(T.FIMALGORITMO)
        self._expect(T.FIMALGORITMO)
        return Program(name.value, declarations, body, line=start.line, column=start.column)

    def _declaracoes(self) -> list[VarDeclaration]:
        self._expect(T.VAR)
        decls = self._declaracao()                 # pelo menos uma
        while self._check(T.IDENT):
            decls.extend(self._declaracao())
        return decls

    def _declaracao(self) -> list[VarDeclaration]:
        """lista_ident ':' tipo  ->  um VarDecl por identificador."""
        names = [self._expect(T.IDENT)]
        while self._match(T.COMMA):
            names.append(self._expect(T.IDENT))
        self._expect(T.COLON)
        ptype = self._tipo()
        return [VarDeclaration(n.value, ptype, line=n.line, column=n.column) for n in names]

    def _tipo(self) -> PortugolType:
        if not self._check(*TYPE_MAP):
            self._error(f"esperado um tipo (inteiro, real, caractere ou logico), "
                        f"encontrado {self._found()}")
        return TYPE_MAP[self._advance().type]


    # -------- COMANDOS --------
    def _bloco(self, *terminators: T) -> list:
        """Lê comandos até encontrar um dos tokens terminadores (sem consumi-lo)."""
        body = []
        while not self._check(*terminators):
            if not self._check(*COMMAND_START):
                self._error(f"esperado um comando ou {_names(terminators)}, "
                            f"encontrado {self._found()}")
            body.append(self._comando())
        return body

    def _comando(self):
        handlers = {
            T.IDENT: self._atribuicao,
            T.LEIA: self._leitura,
            T.ESCREVA: self._escrita,
            T.SE: self._condicional,
            T.ENQUANTO: self._enquanto,
            T.PARA: self._para,
        }
        return handlers[self.current.type]()

    def _atribuicao(self) -> Assign:
        tok = self._advance()
        target = Identifier(tok.value, line=tok.line, column=tok.column)
        self._expect(T.ASSIGN, "'<-' ou '='")
        value = self._expressao()
        return Assign(target, value, line=tok.line, column=tok.column)

    def _leitura(self) -> Read:
        start = self._expect(T.LEIA)
        self._expect(T.LPAREN)
        tok = self._expect(T.IDENT, "o nome de uma variável")
        self._expect(T.RPAREN)
        return Read(Identifier(tok.value, line=tok.line, column=tok.column),
                    line=start.line, column=start.column)

    def _escrita(self) -> Write:
        start = self._expect(T.ESCREVA)
        self._expect(T.LPAREN)
        args = [self._expressao()]
        while self._match(T.COMMA):
            args.append(self._expressao())
        self._expect(T.RPAREN)
        return Write(args, line=start.line, column=start.column)

    def _condicional(self) -> If:
        start = self._expect(T.SE)
        condition = self._expressao()
        self._expect(T.ENTAO)
        then_body = self._bloco(T.SENAO, T.FIMSE)
        else_body = []
        if self._match(T.SENAO):
            else_body = self._bloco(T.FIMSE)
        self._expect(T.FIMSE)
        return If(condition, then_body, else_body, line=start.line, column=start.column)

    def _enquanto(self) -> While:
        start = self._expect(T.ENQUANTO)
        condition = self._expressao()
        self._expect(T.FACA)
        body = self._bloco(T.FIMENQUANTO)
        self._expect(T.FIMENQUANTO)
        return While(condition, body, line=start.line, column=start.column)

    def _para(self) -> For:
        start = self._expect(T.PARA)
        tok = self._expect(T.IDENT, "o nome da variável de controle")
        var = Identifier(tok.value, line=tok.line, column=tok.column)
        self._expect(T.DE)
        first = self._expressao()
        self._expect(T.ATE)
        last = self._expressao()
        self._expect(T.FACA)
        body = self._bloco(T.FIMPARA)
        self._expect(T.FIMPARA)
        return For(var, first, last, body, line=start.line, column=start.column)


    # ----- Expressões - uma função por nível de precedência (menor -> maior) -----
    def _expressao(self):
        return self._expr_ou()

    def _binary_left(self, operand, *ops: T):
        """Laço comum dos níveis associativos à esquerda: operando { op operando }."""
        left = operand()
        while (op := self._match(*ops)):
            right = operand()
            left = BinaryOp(op.type, left, right, line=op.line, column=op.column)
        return left

    def _expr_ou(self):
        return self._binary_left(self._expr_e, T.OU)

    def _expr_e(self):
        return self._binary_left(self._expr_nao, T.E)

    def _expr_nao(self):
        if (op := self._match(T.NAO)):
            return UnaryOp(T.NAO, self._expr_nao(), line=op.line, column=op.column)
        return self._expr_rel()

    def _expr_rel(self):
        left = self._expr_arit()
        if (op := self._match(*REL_OPS)):
            right = self._expr_arit()
            left = BinaryOp(op.type, left, right, line=op.line, column=op.column)
            if self._check(*REL_OPS):
                self._error("operadores relacionais não podem ser encadeados "
                            "(use 'e' para combinar comparações)")
        return left

    def _expr_arit(self):
        return self._binary_left(self._termo, T.PLUS, T.MINUS)

    def _termo(self):
        return self._binary_left(self._fator, T.MULT, T.DIV)

    def _fator(self):
        tok = self.current
        pos = {"line": tok.line, "column": tok.column}

        if tok.type in (T.PLUS, T.MINUS):
            self._advance()
            return UnaryOp(tok.type, self._fator(), **pos)
        if tok.type is T.INT_LIT:
            self._advance()
            return Literal(tok.value, PortugolType.INTEIRO, **pos)
        if tok.type is T.REAL_LIT:
            self._advance()
            return Literal(tok.value, PortugolType.REAL, **pos)
        if tok.type is T.STRING_LIT:
            self._advance()
            return Literal(tok.value, PortugolType.CARACTERE, **pos)
        if tok.type in (T.VERDADEIRO, T.FALSO):
            self._advance()
            return Literal(tok.value, PortugolType.LOGICO, **pos)
        if tok.type is T.IDENT:
            self._advance()
            return Identifier(tok.value, **pos)
        if tok.type is T.LPAREN:
            self._advance()
            inner = self._expressao()
            self._expect(T.RPAREN)
            return inner                      # parênteses não geram nó na AST

        self._error(f"esperado uma expressão, encontrado {self._found()}")


# ----------------------------------------------------------------------
# Função Main e Execução
# ----------------------------------------------------------------------

def main():

    from src.lexer.lexicon_analyser import Lexer

    padrao = Path(__file__).parent.parent.parent / "examples" / "erro_sintatico.alg"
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

    print(format_tree(programa))

if __name__ == "__main__":
    main()
