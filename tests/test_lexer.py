"""
test_lexer.py - Testes do analisador léxico.

Executar:  python -m unittest -v tests.test_lexer
"""

import unittest

from src.lexer.lexicon_analyser import Lexer
from src.lexer.token_types import TokenType as T

PROGRAMA_MEDIA = '''algoritmo "media"
var
   n1, n2, media: real
inicio
   // entrada de dados
   escreva("Digite duas notas")
   leia(n1)
   leia(n2)
   media <- (n1 + n2) / 2
   se (media >= 7.0) entao
      escreva("Aprovado")
   senao
      escreva("Reprovado")
   fimse
fimalgoritmo
'''


def lex(src):
    lx = Lexer(src)
    toks = lx.tokenize()
    return toks, lx.errors


def types(src):
    return [t.type for t in lex(src)[0]]


class TestTokensValidos(unittest.TestCase):
    def test_programa_completo_sem_erros(self):
        toks, errs = lex(PROGRAMA_MEDIA)
        self.assertEqual(errs, [])
        self.assertEqual(toks[0].type, T.ALGORITMO)
        self.assertEqual(toks[-2].type, T.FIMALGORITMO)
        self.assertEqual(toks[-1].type, T.EOF)

    def test_palavras_reservadas_case_insensitive(self):
        self.assertEqual(types("INICIO Inicio inicio"),
                         [T.INICIO, T.INICIO, T.INICIO, T.EOF])

    def test_literal_e_sinonimo_de_caractere(self):
        self.assertEqual(types("literal caractere"), [T.CARACTERE, T.CARACTERE, T.EOF])

    def test_identificador_normalizado_em_minusculo(self):
        tok = lex("Total_1")[0][0]
        self.assertEqual((tok.type, tok.lexeme, tok.value), (T.IDENT, "Total_1", "total_1"))

    def test_operadores_de_dois_caracteres(self):
        self.assertEqual(types("<- <= >= == !="),
                         [T.ASSIGN, T.LE, T.GE, T.EQ, T.NE, T.EOF])

    def test_operadores_de_um_caractere(self):
        self.assertEqual(types("= < > + - * /"),
                         [T.ASSIGN, T.LT, T.GT, T.PLUS, T.MINUS, T.MULT, T.DIV, T.EOF])

    def test_operadores_logicos_sao_palavras(self):
        self.assertEqual(types("e ou nao"), [T.E, T.OU, T.NAO, T.EOF])

    def test_delimitadores(self):
        self.assertEqual(types("( ) , :"),
                         [T.LPAREN, T.RPAREN, T.COMMA, T.COLON, T.EOF])

    def test_literais_numericos(self):
        toks, errs = lex("42 3.14")
        self.assertEqual(errs, [])
        self.assertEqual((toks[0].type, toks[0].value), (T.INT_LIT, 42))
        self.assertEqual((toks[1].type, toks[1].value), (T.REAL_LIT, 3.14))

    def test_constantes_logicas(self):
        toks, _ = lex("verdadeiro falso")
        self.assertIs(toks[0].value, True)
        self.assertIs(toks[1].value, False)

    def test_texto_com_escapes(self):
        tok = lex(r'"a\"b\nc"')[0][0]
        self.assertEqual(tok.type, T.STRING_LIT)
        self.assertEqual(tok.value, 'a"b\nc')

    def test_barras_dentro_de_texto_nao_sao_comentario(self):
        toks, errs = lex('"http://x /* y */"')
        self.assertEqual(errs, [])
        self.assertEqual(toks[0].value, "http://x /* y */")

    def test_maximal_munch_atribuicao(self):
        # 'a<-1' é atribuição, não 'a < -1'
        self.assertEqual(types("a<-1"), [T.IDENT, T.ASSIGN, T.INT_LIT, T.EOF])


class TestEspacosEComentarios(unittest.TestCase):
    def test_comentarios_nao_geram_tokens(self):
        src = "a // linha\n/* bloco\nmulti */ b"
        self.assertEqual(types(src), [T.IDENT, T.IDENT, T.EOF])

    def test_barra_sozinha_e_divisao(self):
        self.assertEqual(types("a / b"), [T.IDENT, T.DIV, T.IDENT, T.EOF])

    def test_posicao_apos_comentario_de_bloco(self):
        toks, _ = lex("/* a\nb */ x")
        self.assertEqual((toks[0].line, toks[0].column), (2, 6))

    def test_linhas_e_colunas(self):
        toks, _ = lex("se (x)\n  fimse")
        self.assertEqual([(t.line, t.column) for t in toks[:5]],
                         [(1, 1), (1, 4), (1, 5), (1, 6), (2, 3)])


class TestErrosLexicos(unittest.TestCase):
    def test_caractere_invalido(self):
        toks, errs = lex("a <- 5 @ 3")
        self.assertEqual(len(errs), 1)
        self.assertEqual((errs[0].line, errs[0].column), (1, 8))
        self.assertIn("'@'", errs[0].message)
        # a análise continua depois do erro
        self.assertEqual([t.type for t in toks][-3:], [T.INT_LIT, T.INT_LIT, T.EOF])

    def test_identificador_malformado(self):
        _, errs = lex("x <- 2abc")
        self.assertEqual(len(errs), 1)
        self.assertIn("identificador malformado", errs[0].message)
        self.assertEqual((errs[0].line, errs[0].column), (1, 6))

    def test_numero_malformado(self):
        _, errs = lex("3.5x")
        self.assertIn("número malformado", errs[0].message)

    def test_texto_nao_terminado_so_afeta_a_linha(self):
        toks, errs = lex('escreva("abc\nfimalgoritmo')
        self.assertEqual(len(errs), 1)
        self.assertEqual(errs[0].line, 1)
        self.assertEqual(toks[-2].type, T.FIMALGORITMO)

    def test_escape_invalido(self):
        _, errs = lex(r'"a\qb"')
        self.assertIn("escape inválida", errs[0].message)

    def test_comentario_de_bloco_nao_terminado(self):
        _, errs = lex("x\n  /* nunca fecha\n y")
        self.assertEqual((errs[0].line, errs[0].column), (2, 3))

    def test_letra_acentuada_em_identificador(self):
        _, errs = lex("média")
        self.assertEqual(len(errs), 1)
        self.assertIn("ASCII", errs[0].message)

    def test_multiplos_erros_sao_acumulados(self):
        _, errs = lex("a @ b\nc # d\n2x")
        self.assertEqual([e.line for e in errs], [1, 2, 3])

    def test_tokenize_pode_ser_chamado_duas_vezes(self):
        lx = Lexer("a @ b")
        lx.tokenize()
        lx.tokenize()
        self.assertEqual(len(lx.errors), 1)


if __name__ == "__main__":
    unittest.main()