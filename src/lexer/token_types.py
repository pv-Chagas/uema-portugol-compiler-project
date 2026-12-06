from enum import Enum, auto

class TokenType(Enum):

    # ----- ESTRUTURA BÁSICA -----
    ALGORITMO = auto()
    INICIO = auto()
    FIMALGORITMO = auto()
    VAR = auto()

    # ----- Tipos primitivos -----
    INTEIRO = auto()
    REAL = auto()
    CARACTERE = auto()   # 'literal' é sinônimo e também gera CARACTERE
    LOGICO = auto()

    # ----- Entrada e saída -----
    LEIA = auto()
    ESCREVA = auto()

    # ----- Condicional -----
    SE = auto()
    ENTAO = auto()
    SENAO = auto()
    FIMSE = auto()

    # ----- Repetição -----
    ENQUANTO = auto()
    FACA = auto()
    FIMENQUANTO = auto()
    PARA = auto()
    DE = auto()
    ATE = auto()
    FIMPARA = auto()

    # ----- Constantes lógicas -----
    VERDADEIRO = auto()
    FALSO = auto()

    # ----- Operadores lógicos (palavras reservadas) -----
    E = auto()
    OU = auto()
    NAO = auto()

    # ----- Atribuição -----
    ASSIGN = auto()      # '<-' OU '='

    # ----- Aritméticos -----
    PLUS = auto()        # +
    MINUS = auto()       # -
    MULT = auto()        # *
    DIV = auto()         # /

    # ----- Relacionais -----
    GT = auto()          # >
    LT = auto()          # <
    GE = auto()          # >=
    LE = auto()          # <=
    EQ = auto()          # ==
    NE = auto()          # !=

    # ----- Identificador e literais -----
    IDENT = auto()       # nome de variável
    INT_LIT = auto()     # 42
    REAL_LIT = auto()    # 3.14
    STRING_LIT = auto()  # "texto"  (valor do tipo caractere/literal)

    # ----- Delimitadores -----
    LPAREN = auto()      # (
    RPAREN = auto()      # )
    COMMA = auto()       # ,
    COLON = auto()       # :

    # ----- Controle -----
    EOF = auto()         # fim do arquivo (End Of File)



#============================================
# PALAVRAS RESERVADAS
#============================================

KEYWORDS = {
    # estrutura básica
    "algoritmo":    TokenType.ALGORITMO,
    "inicio":       TokenType.INICIO,
    "fimalgoritmo": TokenType.FIMALGORITMO,
    "var":          TokenType.VAR,

    # tipos primitivos
    "inteiro":      TokenType.INTEIRO,
    "real":         TokenType.REAL,
    "caractere":    TokenType.CARACTERE,
    "literal":      TokenType.CARACTERE,   # sinônimo de caractere
    "logico":       TokenType.LOGICO,

    # E/S
    "leia":         TokenType.LEIA,
    "escreva":      TokenType.ESCREVA,

    # estrutura de condicional
    "se":           TokenType.SE,
    "entao":        TokenType.ENTAO,
    "senao":        TokenType.SENAO,
    "fimse":        TokenType.FIMSE,

    # estrutura de repetição
    "enquanto":     TokenType.ENQUANTO,
    "faca":         TokenType.FACA,
    "fimenquanto":  TokenType.FIMENQUANTO,
    "para":         TokenType.PARA,
    "de":           TokenType.DE,
    "ate":          TokenType.ATE,
    "fimpara":      TokenType.FIMPARA,

    # constantes lógicas
    "verdadeiro":   TokenType.VERDADEIRO,
    "falso":        TokenType.FALSO,

    # operadores lógicos
    "e":            TokenType.E,
    "ou":           TokenType.OU,
    "nao":          TokenType.NAO,
}


#============================================
# OPERADORES (símbolos)
# Ordenados do MAIOR para o MENOR lexema
#============================================

OPERATORS = {
    # 2 caracteres
    "<-": TokenType.ASSIGN,
    "<=": TokenType.LE,
    ">=": TokenType.GE,
    "==": TokenType.EQ,
    "!=": TokenType.NE,

    # 1 caractere
    "=":  TokenType.ASSIGN,
    "<":  TokenType.LT,
    ">":  TokenType.GT,
    "+":  TokenType.PLUS,
    "-":  TokenType.MINUS,
    "*":  TokenType.MULT,
    "/":  TokenType.DIV,
}


#============================================
# DELIMITADORES
#============================================

DELIMITERS = {
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    ",": TokenType.COMMA,
    ":": TokenType.COLON,
}


# Lista pronta para o lexer percorrer na ordem correta (maior -> menor)
OPERATORS_BY_LENGTH = sorted(OPERATORS, key=len, reverse=True)

# Caracteres que podem iniciar um operador (útil para o dispatch do lexer)
OPERATOR_START_CHARS = {op[0] for op in OPERATORS}