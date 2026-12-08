"""
test_parser.py - Testes do analisador sintático.

Executar:  python -m unittest -v tests.test_parser

As árvores esperadas são montadas com os próprios nós da AST; como line/column
não entram no ==, os testes comparam só a ESTRUTURA.
"""

import unittest

from src.parser.ast_nodes import (
    PortugolType as P, Program, VarDeclaration, Assign, Read, Write, If, While, For,
    Literal, Identifier, UnaryOp, BinaryOp,
)
from src.errors import SyntacticError
from src.lexer.lexicon_analyser import Lexer
from src.parser.syntactic_analyser import Parser
from src.lexer.token_types import TokenType as T


def parse(src):
    lexer = Lexer(src)
    tokens = lexer.tokenize()
    assert not lexer.errors, lexer.errors        # o parser só recebe código lexicamente válido
    return Parser(tokens).parse()


def prog(body="", decls=""):
    """Embrulha um trecho num programa mínimo."""
    return parse(f'algoritmo "t"\n{decls}\ninicio\n{body}\nfimalgoritmo\n')


def body_of(body, decls=""):
    return prog(body, decls).body


def expr_of(expression):
    """Devolve a AST de uma expressão (via atribuição x <- expressão)."""
    return body_of(f"x <- {expression}")[0].value


def num(n):
    return Literal(n, P.INTEIRO)


def ident(name):
    return Identifier(name)


def err(src):
    """Devolve o SyntacticError levantado por `src` (falha se não houver)."""
    with unittest.TestCase().assertRaises(SyntacticError) as cm:
        parse(src)
    return cm.exception


# ---------------------------------------------------------------------------
class TestEstrutura(unittest.TestCase):
    def test_programa_minimo(self):
        self.assertEqual(parse('algoritmo "x" inicio fimalgoritmo'), Program("x", [], []))

    def test_palavras_reservadas_case_insensitive(self):
        self.assertEqual(parse('ALGORITMO "x" INICIO FimAlgoritmo'), Program("x", [], []))

    def test_declaracoes_viram_um_vardecl_por_variavel(self):
        p = prog(decls="var\n  a, b: inteiro\n  c: real\n  nome: literal\n  ok: logico")
        self.assertEqual(p.declarations, [
            VarDeclaration("a", P.INTEIRO), VarDeclaration("b", P.INTEIRO),
            VarDeclaration("c", P.REAL), VarDeclaration("nome", P.CARACTERE), VarDeclaration("ok", P.LOGICO),
        ])

    def test_posicao_do_vardecl(self):
        d = prog(decls="var\n  a: inteiro").declarations[0]
        self.assertEqual((d.line, d.column), (3, 3))

    def test_programa_completo(self):
        p = parse('''algoritmo "media"
        var
           n1, n2, media: real
        inicio
           // entrada
           escreva("Digite duas notas")
           leia(n1)
           leia(n2)
           media <- (n1 + n2) / 2
           se (media >= 7.0) entao
              escreva("Aprovado")
           senao
              escreva("Reprovado")
           fimse
        fimalgoritmo''')
        self.assertEqual(len(p.declarations), 3)
        self.assertEqual(
            [type(s).__name__ for s in p.body],
            ["Write", "Read", "Read", "Assign", "If"])


class TestComandos(unittest.TestCase):
    def test_atribuicao_com_seta_e_com_igual(self):
        esperado = [Assign(ident("x"), num(1))]
        self.assertEqual(body_of("x <- 1"), esperado)
        self.assertEqual(body_of("x = 1"), esperado)

    def test_leia(self):
        self.assertEqual(body_of("leia(x)"), [Read(ident("x"))])

    def test_escreva_varios_argumentos(self):
        self.assertEqual(body_of('escreva("m: ", x, 2)'),
                         [Write([Literal("m: ", P.CARACTERE), ident("x"), num(2)])])

    def test_se_sem_senao(self):
        self.assertEqual(
            body_of("se x > 0 entao\n y <- 1\nfimse"),
            [If(BinaryOp(T.GT, ident("x"), num(0)), [Assign(ident("y"), num(1))], [])])

    def test_se_com_senao(self):
        node = body_of("se x > 0 entao\n y <- 1\nsenao\n y <- 2\nfimse")[0]
        self.assertEqual(node.then_body, [Assign(ident("y"), num(1))])
        self.assertEqual(node.else_body, [Assign(ident("y"), num(2))])

    def test_se_com_parenteses_e_conectivo_logico(self):
        # os parênteses são só expressões: 'se (a > 1) e (b > 2) entao' é válido
        cond = body_of("se (a > 1) e (b > 2) entao\nfimse")[0].condition
        self.assertEqual(cond, BinaryOp(T.E,
                                        BinaryOp(T.GT, ident("a"), num(1)),
                                        BinaryOp(T.GT, ident("b"), num(2))))

    def test_se_aninhado(self):
        node = body_of("se a entao\n se b entao\n x <- 1\n fimse\nfimse")[0]
        self.assertIsInstance(node.then_body[0], If)

    def test_enquanto(self):
        self.assertEqual(
            body_of("enquanto i < 10 faca\n i <- i + 1\nfimenquanto"),
            [While(BinaryOp(T.LT, ident("i"), num(10)),
                   [Assign(ident("i"), BinaryOp(T.PLUS, ident("i"), num(1)))])])

    def test_para(self):
        self.assertEqual(
            body_of("para i de 1 ate n faca\n escreva(i)\nfimpara"),
            [For(ident("i"), num(1), ident("n"), [Write([ident("i")])])])

    def test_bloco_vazio_e_valido(self):
        self.assertEqual(body_of("enquanto a faca\nfimenquanto"), [While(ident("a"), [])])


class TestExpressoes(unittest.TestCase):
    def test_multiplicacao_antes_da_soma(self):
        self.assertEqual(expr_of("1 + 2 * 3"),
                         BinaryOp(T.PLUS, num(1), BinaryOp(T.MULT, num(2), num(3))))

    def test_associatividade_a_esquerda(self):
        self.assertEqual(expr_of("a - b - c"),
                         BinaryOp(T.MINUS, BinaryOp(T.MINUS, ident("a"), ident("b")), ident("c")))
        self.assertEqual(expr_of("a / b * c"),
                         BinaryOp(T.MULT, BinaryOp(T.DIV, ident("a"), ident("b")), ident("c")))

    def test_parenteses_mudam_a_precedencia(self):
        self.assertEqual(expr_of("(1 + 2) * 3"),
                         BinaryOp(T.MULT, BinaryOp(T.PLUS, num(1), num(2)), num(3)))

    def test_menos_unario(self):
        self.assertEqual(expr_of("-a"), UnaryOp(T.MINUS, ident("a")))
        self.assertEqual(expr_of("5 - -3"),
                         BinaryOp(T.MINUS, num(5), UnaryOp(T.MINUS, num(3))))

    def test_e_tem_precedencia_sobre_ou(self):
        self.assertEqual(expr_of("a ou b e c"),
                         BinaryOp(T.OU, ident("a"), BinaryOp(T.E, ident("b"), ident("c"))))

    def test_nao_e_mais_fraco_que_relacional(self):
        self.assertEqual(expr_of("nao a > b"),
                         UnaryOp(T.NAO, BinaryOp(T.GT, ident("a"), ident("b"))))

    def test_nao_duplo(self):
        self.assertEqual(expr_of("nao nao a"), UnaryOp(T.NAO, UnaryOp(T.NAO, ident("a"))))

    def test_relacional_mais_fraco_que_aritmetico(self):
        self.assertEqual(expr_of("a + 1 >= b * 2"),
                         BinaryOp(T.GE,
                                  BinaryOp(T.PLUS, ident("a"), num(1)),
                                  BinaryOp(T.MULT, ident("b"), num(2))))

    def test_literais(self):
        self.assertEqual(expr_of("3.5"), Literal(3.5, P.REAL))
        self.assertEqual(expr_of('"oi"'), Literal("oi", P.CARACTERE))
        self.assertEqual(expr_of("verdadeiro"), Literal(True, P.LOGICO))
        self.assertEqual(expr_of("falso"), Literal(False, P.LOGICO))

    def test_posicao_do_operador_binario(self):
        node = expr_of("1 + 2")                      # 'x <- 1 + 2' na linha 4 do programa
        self.assertEqual((node.line, node.column), (4, 8))


class TestErrosSintaticos(unittest.TestCase):
    def test_falta_fimalgoritmo(self):
        e = err('algoritmo "x"\ninicio\n  x <- 1\n')
        self.assertIn("esperado um comando ou 'fimalgoritmo'", e.message)
        self.assertIn("fim do arquivo", e.message)

    def test_falta_entao(self):
        e = err('algoritmo "x" inicio\n se a\n x <- 1\n fimse\nfimalgoritmo')
        self.assertIn("esperado 'entao'", e.message)
        self.assertEqual(e.line, 3)

    def test_falta_fimse(self):
        e = err('algoritmo "x" inicio\n se a entao\n x <- 1\nfimalgoritmo')
        self.assertIn("'senao' ou 'fimse'", e.message)
        self.assertIn("'fimalgoritmo'", e.message)

    def test_fim_errado_para_o_bloco(self):
        e = err('algoritmo "x" inicio\n enquanto a faca\n x <- 1\n fimpara\nfimalgoritmo')
        self.assertIn("'fimenquanto'", e.message)

    def test_expressao_faltando(self):
        e = err('algoritmo "x" inicio\n x <-\nfimalgoritmo')
        self.assertIn("esperado uma expressão", e.message)
        self.assertEqual((e.line, e.column), (3, 1))

    def test_parentese_nao_fechado(self):
        e = err('algoritmo "x" inicio\n x <- (1 + 2\nfimalgoritmo')
        self.assertIn("esperado ')'", e.message)

    def test_relacionais_encadeados(self):
        e = err('algoritmo "x" inicio\n x <- 1 < 2 < 3\nfimalgoritmo')
        self.assertIn("encadeados", e.message)

    def test_comparacao_nao_e_comando(self):
        e = err('algoritmo "x" inicio\n x == 1\nfimalgoritmo')
        self.assertIn("esperado '<-' ou '='", e.message)
        self.assertIn("'=='", e.message)

    def test_var_sem_declaracao(self):
        e = err('algoritmo "x"\nvar\ninicio\nfimalgoritmo')
        self.assertIn("esperado um identificador", e.message)

    def test_tipo_invalido(self):
        e = err('algoritmo "x"\nvar a: numero\ninicio\nfimalgoritmo')
        self.assertIn("esperado um tipo", e.message)
        self.assertIn("'numero'", e.message)

    def test_declaracao_sem_dois_pontos(self):
        e = err('algoritmo "x"\nvar a inteiro\ninicio\nfimalgoritmo')
        self.assertIn("esperado ':'", e.message)

    def test_falta_nome_do_algoritmo(self):
        e = err("algoritmo inicio fimalgoritmo")
        self.assertIn("nome do algoritmo", e.message)

    def test_codigo_depois_do_fim(self):
        e = err('algoritmo "x" inicio fimalgoritmo\nx <- 1')
        self.assertIn("após 'fimalgoritmo'", e.message)
        self.assertEqual(e.line, 2)

    def test_arquivo_vazio(self):
        e = err("")
        self.assertIn("esperado 'algoritmo'", e.message)

    def test_leia_exige_variavel(self):
        e = err('algoritmo "x" inicio\n leia(5)\nfimalgoritmo')
        self.assertIn("nome de uma variável", e.message)

    def test_para_incompleto(self):
        e = err('algoritmo "x" inicio\n para i 1 ate 5 faca\n fimpara\nfimalgoritmo')
        self.assertIn("esperado 'de'", e.message)

    def test_formato_da_mensagem(self):
        self.assertEqual(
            str(err('algoritmo "x" inicio\n x <-\nfimalgoritmo')),
            "Erro sintático (linha 3, coluna 1): esperado uma expressão, "
            "encontrado 'fimalgoritmo'")


if __name__ == "__main__":
    unittest.main()