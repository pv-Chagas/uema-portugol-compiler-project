"""
test_semantic.py - Testes da Tabela de Símbolos e do Analisador Semântico.

Executar:  python -m unittest -v tests.test_semantic
"""

import unittest

from src.parser.ast_nodes import PortugolType as P
from src.lexer.lexicon_analyser import Lexer
from src.parser.syntactic_analyser import Parser
from src.semantic.semantic_analyser import SemanticAnalyzer
from src.semantic.symbol_table import SymbolTable


def analyze(body="", decls=""):
    """Compila um programa mínimo e devolve (programa, analisador, erros).

    Layout: linha 1 = algoritmo, decls a partir da linha 2, depois 'inicio',
    e o corpo na linha seguinte.
    """
    src = f'algoritmo "t"\n{decls}\ninicio\n{body}\nfimalgoritmo\n'
    lexer = Lexer(src)
    tokens = lexer.tokenize()
    assert not lexer.errors, lexer.errors
    program = Parser(tokens).parse()
    analyzer = SemanticAnalyzer()
    errors = analyzer.analyze(program)
    return program, analyzer, errors


def errors_of(body="", decls=""):
    return analyze(body, decls)[2]


def messages(body="", decls=""):
    return [e.message for e in errors_of(body, decls)]


VARS = "var\n  i, n: inteiro\n  r: real\n  s: caractere\n  b: logico"


# ---------------------------------------------------------------------------
class TestTabelaDeSimbolos(unittest.TestCase):
    def test_declarar_e_consultar(self):
        st = SymbolTable()
        sym = st.declare("x", P.INTEIRO, 3, 4)
        self.assertEqual((sym.name, sym.type, sym.scope, sym.line), ("x", P.INTEIRO, "global", 3))
        self.assertIs(st.lookup("x"), sym)
        self.assertIn("x", st)
        self.assertIsNone(st.lookup("y"))

    def test_duplicata_no_mesmo_escopo_e_erro_de_uso(self):
        st = SymbolTable()
        st.declare("x", P.INTEIRO, 1, 1)
        with self.assertRaises(ValueError):
            st.declare("x", P.REAL, 2, 1)

    def test_escopos_aninhados(self):
        st = SymbolTable()
        st.declare("x", P.INTEIRO, 1, 1)
        st.enter_scope("funcao")
        self.assertEqual(st.scope_name, "funcao")
        self.assertIsNotNone(st.lookup("x"))             # enxerga o escopo externo
        self.assertIsNone(st.lookup_local("x"))          # mas não é local
        st.declare("x", P.REAL, 5, 1)                    # sombreamento é permitido
        self.assertEqual(st.lookup("x").type, P.REAL)
        st.exit_scope()
        self.assertEqual(st.lookup("x").type, P.INTEIRO)

    def test_escopo_global_nao_pode_ser_encerrado(self):
        with self.assertRaises(RuntimeError):
            SymbolTable().exit_scope()

    def test_tabela_preenchida_pelo_analisador(self):
        _, analyzer, errors = analyze(decls=VARS)
        self.assertEqual(errors, [])
        self.assertEqual([(s.name, s.type) for s in analyzer.symbols.symbols()],
                         [("i", P.INTEIRO), ("n", P.INTEIRO), ("r", P.REAL),
                          ("s", P.CARACTERE), ("b", P.LOGICO)])

    def test_format_table(self):
        _, analyzer, _ = analyze(decls="var\n  x: inteiro")
        linhas = analyzer.symbols.format_table().splitlines()
        self.assertEqual(linhas[0].split(), ["Nome", "Tipo", "Escopo", "Linha"])
        self.assertEqual(linhas[2].split(), ["x", "inteiro", "global", "3"])


class TestProgramasValidos(unittest.TestCase):
    def test_programa_de_media(self):
        _, _, errors = analyze('''
            leia(n)
            r <- n / 2
            se r >= 7.0 entao
               escreva("Aprovado")
            senao
               escreva("Reprovado")
            fimse''', VARS)
        self.assertEqual(errors, [])

    def test_inteiro_pode_ser_atribuido_a_real(self):
        self.assertEqual(errors_of("r <- 5", VARS), [])
        self.assertEqual(errors_of("r <- n + 1", VARS), [])

    def test_mistura_inteiro_e_real_em_operacao(self):
        self.assertEqual(errors_of("r <- n * 2.5 + i", VARS), [])

    def test_para_enquanto_e_logicos(self):
        _, _, errors = analyze('''
            para i de 1 ate n faca
               escreva(i)
            fimpara
            enquanto b e nao (n == 0) faca
               n <- n - 1
            fimenquanto
            b <- (n > 1) ou (r <= 2.5)''', VARS)
        self.assertEqual(errors, [])

    def test_comparacao_de_textos_e_logicos(self):
        self.assertEqual(errors_of('b <- s == "oi"', VARS), [])
        self.assertEqual(errors_of("b <- b != verdadeiro", VARS), [])

    def test_identificadores_case_insensitive(self):
        self.assertEqual(errors_of("TOTAL <- 1", "var Total: inteiro"), [])

    def test_escreva_aceita_qualquer_tipo(self):
        self.assertEqual(errors_of('escreva("a", n, r, b)', VARS), [])


class TestVariaveis(unittest.TestCase):
    def test_uso_sem_declaracao_em_expressao(self):
        errs = errors_of("n <- y + 1", VARS)
        self.assertEqual([e.message for e in errs], ["variável 'y' não declarada"])
        self.assertEqual((errs[0].line, errs[0].column), (8, 6))

    def test_atribuicao_a_variavel_nao_declarada(self):
        self.assertEqual(messages("y <- 1", VARS), ["variável 'y' não declarada"])

    def test_leia_de_variavel_nao_declarada(self):
        self.assertEqual(messages("leia(y)", VARS), ["variável 'y' não declarada"])

    def test_para_com_variavel_nao_declarada(self):
        self.assertIn("variável 'k' não declarada",
                      messages("para k de 1 ate 3 faca\nfimpara", VARS))

    def test_declaracao_duplicada(self):
        errs = errors_of("", "var\n  a: inteiro\n  a: real")
        self.assertEqual(len(errs), 1)
        self.assertIn("'a' já declarada", errs[0].message)
        self.assertIn("linha 3", errs[0].message)
        self.assertEqual((errs[0].line, errs[0].column), (4, 3))

    def test_duplicata_ignora_maiusculas(self):
        self.assertEqual(len(errors_of("", "var\n  Total: inteiro\n  TOTAL: inteiro")), 1)

    def test_duplicata_na_mesma_linha(self):
        self.assertEqual(len(errors_of("", "var a, a: inteiro")), 1)

    def test_duplicata_mantem_o_primeiro_tipo(self):
        _, analyzer, _ = analyze("", "var\n  a: inteiro\n  a: real")
        self.assertEqual(analyzer.symbols.lookup("a").type, P.INTEIRO)


class TestAtribuicao(unittest.TestCase):
    def test_real_em_inteiro_e_permitido(self):
        # conversão implícita (trunca): n <- 2.5 guarda 2
        self.assertEqual(errors_of("n <- 2.5", VARS), [])
        self.assertEqual(errors_of("n <- r", VARS), [])
        self.assertEqual(errors_of("n <- 4 / 2", VARS), [])      # '/' é real, e cabe em inteiro

    def test_conversao_implicita_so_entre_numericos(self):
        self.assertEqual(len(errors_of("r <- verdadeiro", VARS)), 1)
        self.assertEqual(len(errors_of('r <- "1.5"', VARS)), 1)
        self.assertEqual(len(errors_of("b <- 1", VARS)), 1)

    def test_texto_em_numero(self):
        self.assertIn("atribuir caractere", messages('n <- "oi"', VARS)[0])

    def test_numero_em_texto(self):
        self.assertIn("atribuir inteiro", messages("s <- 1", VARS)[0])

    def test_logico_em_inteiro(self):
        self.assertIn("atribuir logico", messages("n <- verdadeiro", VARS)[0])

    def test_posicao_do_erro_de_atribuicao(self):
        e = errors_of('n <- "oi"', VARS)[0]
        self.assertEqual((e.line, e.column), (8, 1))


class TestOperadores(unittest.TestCase):
    def test_aritmetica_com_texto(self):
        errs = errors_of('n <- 1 + "a"', VARS)
        self.assertEqual(len(errs), 1)
        self.assertIn("'+' exige operandos numéricos, mas recebeu inteiro e caractere",
                      errs[0].message)

    def test_posicao_aponta_para_o_operador(self):
        e = errors_of('n <- 1 + "a"', VARS)[0]
        self.assertEqual((e.line, e.column), (8, 8))

    def test_relacional_de_ordem_exige_numeros(self):
        self.assertIn("'<' exige operandos numéricos", messages('b <- s < "x"', VARS)[0])

    def test_igualdade_entre_tipos_diferentes(self):
        self.assertIn("não é possível comparar inteiro com caractere",
                      messages('b <- n == "1"', VARS)[0])

    def test_e_ou_exigem_logicos(self):
        self.assertIn("'e' exige operandos lógicos, mas recebeu inteiro e logico",
                      messages("b <- n e b", VARS)[0])
        self.assertIn("'ou' exige operandos lógicos", messages("b <- n ou r", VARS)[0])

    def test_nao_exige_logico(self):
        self.assertIn("'nao' exige operando lógico, mas recebeu inteiro",
                      messages("b <- nao n", VARS)[0])

    def test_menos_unario_exige_numero(self):
        self.assertIn("unário exige operando numérico", messages("n <- -s", VARS)[0])


class TestCondicoesEPara(unittest.TestCase):
    def test_se_com_condicao_nao_logica(self):
        errs = errors_of("se n entao\nfimse", VARS)
        self.assertEqual(len(errs), 1)
        self.assertIn("condição do 'se' deve ser lógica, mas a expressão é do tipo inteiro",
                      errs[0].message)

    def test_enquanto_com_condicao_nao_logica(self):
        self.assertIn("condição do 'enquanto'", messages("enquanto n + 1 faca\nfimenquanto", VARS)[0])

    def test_para_com_variavel_real(self):
        self.assertIn("variável de controle do 'para' deve ser inteiro, mas 'r' é real",
                      messages("para r de 1 ate 3 faca\nfimpara", VARS)[0])

    def test_para_com_limites_nao_inteiros(self):
        self.assertEqual(messages("para i de 1.5 ate 2.5 faca\nfimpara", VARS),
                         ["o limite inicial do 'para' deve ser inteiro, mas a expressão é do tipo real",
                          "o limite final do 'para' deve ser inteiro, mas a expressão é do tipo real"])

    def test_erros_dentro_de_blocos_sao_encontrados(self):
        self.assertIn("variável 'y' não declarada",
                      messages("se verdadeiro entao\n y <- 1\nfimse", VARS))


class TestAcumuloESemCascata(unittest.TestCase):
    def test_varios_erros_sao_acumulados(self):
        errs = errors_of('n <- "x"\ny <- 1\ns <- 3', VARS)
        self.assertEqual([e.line for e in errs], [8, 9, 10])

    def test_variavel_nao_declarada_nao_gera_erro_em_cascata(self):
        # 'y' é o único problema; nada mais deve ser reportado
        self.assertEqual(len(errors_of("n <- y + 1", VARS)), 1)
        self.assertEqual(len(errors_of("se y > 1 entao\nfimse", VARS)), 1)
        self.assertEqual(len(errors_of("b <- nao y", VARS)), 1)

    def test_formato_da_mensagem(self):
        self.assertEqual(str(errors_of("y <- 1", VARS)[0]),
                         "Erro semântico (linha 8, coluna 1): variável 'y' não declarada")

    def test_analisador_pode_ser_reutilizado(self):
        program, analyzer, errors = analyze("y <- 1", VARS)
        self.assertEqual(len(errors), 1)
        self.assertEqual(len(analyzer.analyze(program)), 1)     # não acumula entre execuções


class TestAnotacaoDeTipos(unittest.TestCase):
    def test_resolved_type_nas_expressoes(self):
        program, _, errors = analyze("r <- n * 2 + 0.5\nb <- n > 1 e nao b\nr <- n / 2", VARS)
        self.assertEqual(errors, [])
        soma, logico, divisao = (s.value for s in program.body)
        self.assertEqual(soma.resolved_type, P.REAL)
        self.assertEqual(soma.left.resolved_type, P.INTEIRO)      # n * 2
        self.assertEqual(logico.resolved_type, P.LOGICO)
        self.assertEqual(divisao.resolved_type, P.REAL)           # inteiro / inteiro

    def test_alvos_e_argumentos_tambem_sao_anotados(self):
        program, _, _ = analyze('escreva("a", n, r)\nleia(s)', VARS)
        write, read = program.body
        self.assertEqual([a.resolved_type for a in write.args],
                         [P.CARACTERE, P.INTEIRO, P.REAL])
        self.assertEqual(read.target.resolved_type, P.CARACTERE)

    def test_resolved_type_nao_afeta_a_igualdade_da_ast(self):
        from src.parser.ast_nodes import Identifier
        self.assertEqual(Identifier("x", resolved_type=P.REAL), Identifier("x"))


if __name__ == "__main__":
    unittest.main()