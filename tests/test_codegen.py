"""
test_codegen.py - Testes do gerador de código C.

Duas camadas:
  1. testes do TEXTO gerado (rápidos, não dependem de compilador);
  2. testes de INTEGRAÇÃO: compila o C gerado com gcc (-Wall -Wextra -Werror),
     executa com uma entrada e confere a saída. São pulados se não houver
     compilador C instalado.

Executar:  python -m unittest -v tests.test_codegen
"""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from src.codegen.code_generator import CodeGenerator, c_string, c_name
from src.lexer.lexicon_analyser import Lexer
from src.parser.syntactic_analyser import Parser
from src.semantic.semantic_analyser import SemanticAnalyzer

CC = shutil.which("gcc") or shutil.which("cc") or shutil.which("clang")

VARS = "var\n  i, n: inteiro\n  r, x: real\n  s, t: caractere\n  b, c: logico"


# ---------------------------------------------------------------------------
# Utilitários
# ---------------------------------------------------------------------------
def analyzed(src):
    lexer = Lexer(src)
    tokens = lexer.tokenize()
    assert not lexer.errors, lexer.errors
    program = Parser(tokens).parse()
    errors = SemanticAnalyzer().analyze(program)
    assert not errors, [str(e) for e in errors]
    return program


def to_c(source):
    return CodeGenerator().generate(analyzed(source))


def wrap(body="", decls=""):
    return f'algoritmo "t"\n{decls}\ninicio\n{body}\nfimalgoritmo\n'


def main_lines(c_code):
    """Linhas de dentro de main(), sem a indentação de 1 nível."""
    lines = c_code.splitlines()
    start = lines.index("int main(void)") + 2
    end = lines.index("    return 0;")
    return [ln[4:] if ln.startswith("    ") else ln for ln in lines[start:end]]


def stmts(body, decls=VARS):
    """Linhas C dos comandos (sem as declarações de variáveis)."""
    lines = main_lines(to_c(wrap(body, decls)))
    if decls and "" in lines:
        lines = lines[lines.index("") + 1:]
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def expr_c(expression, target="r"):
    """Código C da expressão (via atribuição ao alvo `target`)."""
    line = stmts(f"{target} <- {expression}")[0]
    return line.split(" = ", 1)[1].rstrip(";")


def run_c(c_code, stdin=""):
    """Compila (sem nenhum aviso) e executa; devolve a saída padrão."""
    with tempfile.TemporaryDirectory() as tmp:
        src, exe = Path(tmp) / "p.c", Path(tmp) / "p"
        src.write_text(c_code, encoding="utf-8")
        cc = subprocess.run(
            [CC, "-std=c99", "-Wall", "-Wextra", "-Werror", "-Wno-unused-variable",
             "-o", str(exe), str(src)],
            capture_output=True, text=True, encoding="utf-8")
        if cc.returncode != 0:
            raise AssertionError(f"gcc falhou:\n{cc.stderr}\n--- código ---\n{c_code}")
        run = subprocess.run([str(exe)], input=stdin, capture_output=True,
                             text=True, encoding="utf-8", timeout=10)
        return run.stdout


def run_pt(body, decls=VARS, stdin=""):
    return run_c(to_c(wrap(body, decls)), stdin)


# ---------------------------------------------------------------------------
class TestEstruturaDoArquivo(unittest.TestCase):
    PROGRAMA_MEDIA = '''algoritmo "media"
var
   n1, n2, media: real
inicio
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

    ESPERADO = '''\
/* Codigo gerado automaticamente pelo compilador Portugol -> C.
 * Algoritmo: media
 */
#include <stdio.h>

int main(void)
{
    double n1 = 0.0;
    double n2 = 0.0;
    double media = 0.0;

    printf("Digite duas notas");
    scanf("%lf", &n1);
    scanf("%lf", &n2);
    media = (n1 + n2) / 2;
    if (media >= 7.0) {
        printf("Aprovado");
    } else {
        printf("Reprovado");
    }

    return 0;
}
'''

    def test_programa_completo(self):
        self.assertEqual(to_c(self.PROGRAMA_MEDIA), self.ESPERADO)

    def test_includes_minimos(self):
        c = to_c(wrap("n <- 1", "var n: inteiro"))
        self.assertIn("#include <stdio.h>", c)
        self.assertNotIn("stdbool", c)
        self.assertNotIn("string.h", c)
        self.assertNotIn("TAM_TEXTO", c)

    def test_stdbool_com_variavel_ou_literal_logico(self):
        self.assertIn("#include <stdbool.h>", to_c(wrap("", "var b: logico")))
        self.assertIn("#include <stdbool.h>",
                      to_c(wrap("escreva(verdadeiro)", "")))

    def test_string_h_so_quando_usa_funcoes_de_texto(self):
        self.assertNotIn("string.h", to_c(wrap("", "var s: caractere")))
        self.assertIn("#include <string.h>", to_c(wrap('s <- "a"', "var s: caractere")))
        self.assertIn("#include <string.h>", to_c(wrap('b <- s == "a"', "var s: caractere\n b: logico")))

    def test_declaracoes_sao_inicializadas(self):
        lines = main_lines(to_c(wrap("", VARS)))
        self.assertEqual(lines[:8], [
            "int i = 0;", "int n = 0;", "double r = 0.0;", "double x = 0.0;",
            'char s[TAM_TEXTO] = "";', 'char t[TAM_TEXTO] = "";',
            "bool b = false;", "bool c = false;"])

    def test_tamanho_padrao_do_texto(self):
        self.assertIn("#define TAM_TEXTO 256", to_c(wrap("", "var s: caractere")))

    def test_buffer_cresce_com_literal_grande(self):
        c = to_c(wrap(f's <- "{"a" * 300}"', "var s: caractere"))
        self.assertIn("#define TAM_TEXTO 301", c)

    def test_nome_do_algoritmo_nao_fecha_o_comentario(self):
        c = to_c('algoritmo "a*/b" inicio fimalgoritmo')
        self.assertIn("a* /b", c)

    def test_nomes_reservados_do_c_sao_renomeados(self):
        self.assertEqual(c_name("int"), "pt_int")
        self.assertEqual(c_name("main"), "pt_main")
        self.assertEqual(c_name("__x"), "pt___x")
        self.assertEqual(c_name("total"), "total")
        lines = stmts("int <- 1\nfloat <- int + 1", "var int, float: inteiro")
        self.assertEqual(lines, ["pt_int = 1;", "pt_float = pt_int + 1;"])

    def test_exige_ast_analisada(self):
        program = Parser(Lexer(wrap("n <- 1", "var n: inteiro")).tokenize()).parse()
        with self.assertRaises(RuntimeError):
            CodeGenerator().generate(program)

    def test_gerador_pode_ser_reutilizado(self):
        program = analyzed(self.PROGRAMA_MEDIA)
        gen = CodeGenerator()
        self.assertEqual(gen.generate(program), gen.generate(program))


class TestLiteraisDeTexto(unittest.TestCase):
    def test_escapes(self):
        self.assertEqual(c_string('a"b\\c\nd\te'), r'"a\"b\\c\nd\te"')

    def test_caracteres_de_controle_em_octal(self):
        self.assertEqual(c_string("a\x01b"), '"a\\001b"')

    def test_trigrafo_e_neutralizado(self):
        self.assertEqual(c_string("what??/"), '"what?\\?/"')

    def test_acentos_sao_preservados(self):
        self.assertEqual(c_string("Olá"), '"Olá"')


class TestExpressoes(unittest.TestCase):
    def test_literais(self):
        self.assertEqual(expr_c("2.5"), "2.5")
        self.assertEqual(expr_c("3"), "3")
        self.assertEqual(expr_c("verdadeiro", "b"), "true")
        self.assertEqual(expr_c("falso", "b"), "false")

    def test_precedencia_sem_parenteses_desnecessarios(self):
        self.assertEqual(expr_c("1 + 2 * 3"), "1 + 2 * 3")
        self.assertEqual(expr_c("(i * n) + 1"), "i * n + 1")
        self.assertEqual(expr_c("(i + n) * 3"), "(i + n) * 3")

    def test_associatividade_a_esquerda(self):
        self.assertEqual(expr_c("i - n - i"), "i - n - i")
        self.assertEqual(expr_c("i - (n - i)"), "i - (n - i)")
        self.assertEqual(expr_c("i * (n * i)"), "i * (n * i)")

    def test_divisao_de_inteiros_vira_real(self):
        self.assertEqual(expr_c("i / n"), "(double) i / n")
        self.assertEqual(expr_c("(i + n) / 2"), "(double) (i + n) / 2")
        self.assertEqual(expr_c("i / n * 2"), "(double) i / n * 2")
        self.assertEqual(expr_c("2 * (i / n)"), "2 * ((double) i / n)")

    def test_divisao_com_real_nao_precisa_de_cast(self):
        self.assertEqual(expr_c("r / 2"), "r / 2")
        self.assertEqual(expr_c("i / 2.0"), "i / 2.0")
        self.assertEqual(expr_c("i / (n / 2)"), "i / ((double) n / 2)")

    def test_unarios(self):
        self.assertEqual(expr_c("-i"), "-i")
        self.assertEqual(expr_c("-(i + n)"), "-(i + n)")
        self.assertEqual(expr_c("-i * n"), "-i * n")
        self.assertEqual(expr_c("5 - -3"), "5 - -3")

    def test_menos_duplo_nao_vira_decremento(self):
        self.assertEqual(expr_c("- -i"), "-(-i)")
        self.assertEqual(expr_c("-(-i)"), "-(-i)")
        self.assertEqual(expr_c("+ +i"), "+(+i)")

    def test_operadores_logicos(self):
        self.assertEqual(expr_c("nao b", "b"), "!b")
        self.assertEqual(expr_c("nao (i == n)", "b"), "!(i == n)")
        self.assertEqual(expr_c("nao i == n", "b"), "!(i == n)")
        self.assertEqual(expr_c("b e c e b", "b"), "b && c && b")
        self.assertEqual(expr_c("i > 1 e n < 2", "b"), "i > 1 && n < 2")

    def test_e_dentro_de_ou_ganha_parenteses(self):
        self.assertEqual(expr_c("b ou c e b", "b"), "b || (c && b)")
        self.assertEqual(expr_c("c e b ou b", "b"), "(c && b) || b")
        self.assertEqual(expr_c("(b ou c) e b", "b"), "(b || c) && b")
        self.assertEqual(expr_c("b ou c ou b", "b"), "b || c || b")

    def test_relacionais(self):
        for pt, c in [(">", ">"), ("<", "<"), (">=", ">="), ("<=", "<="), ("==", "=="), ("!=", "!=")]:
            self.assertEqual(expr_c(f"i {pt} n", "b"), f"i {c} n")

    def test_igualdade_de_textos_usa_strcmp(self):
        self.assertEqual(expr_c('s == "oi"', "b"), 'strcmp(s, "oi") == 0')
        self.assertEqual(expr_c("s != t", "b"), "strcmp(s, t) != 0")
        self.assertEqual(expr_c("nao (s == t)", "b"), "!(strcmp(s, t) == 0)")

    def test_igualdade_de_logicos_e_direta(self):
        self.assertEqual(expr_c("b == c", "b"), "b == c")


class TestComandos(unittest.TestCase):
    # ----- atribuição -----
    def test_atribuicao_simples(self):
        self.assertEqual(stmts("n <- 1\nr <- n"), ["n = 1;", "r = n;"])

    def test_real_em_inteiro_usa_cast_explicito(self):
        self.assertEqual(stmts("n <- r"), ["n = (int) r;"])
        self.assertEqual(stmts("n <- r * 2"), ["n = (int) (r * 2);"])
        self.assertEqual(stmts("n <- 4 / 2"), ["n = (int) ((double) 4 / 2);"])
        self.assertEqual(stmts("n <- -2.5"), ["n = (int) -2.5;"])

    def test_atribuicao_de_texto_usa_strcpy(self):
        self.assertEqual(stmts('s <- "oi"\ns <- t'), ['strcpy(s, "oi");', "strcpy(s, t);"])

    # ----- leitura -----
    def test_leia_por_tipo(self):
        self.assertEqual(stmts("leia(n)\nleia(r)\nleia(s)"),
                         ['scanf("%d", &n);', 'scanf("%lf", &r);',
                          'scanf(" %255[^\\n]", s);'])

    def test_leia_logico_usa_funcao_auxiliar(self):
        c = to_c(wrap("leia(b)", "var b: logico"))
        self.assertIn("b = ler_logico();", c)
        self.assertIn("static bool ler_logico(void)", c)
        self.assertIn("#include <string.h>", c)

    def test_funcao_auxiliar_so_quando_necessaria(self):
        self.assertNotIn("ler_logico", to_c(wrap("leia(n)", "var n: inteiro")))

    # ----- escrita -----
    def test_escreva_literal_vai_para_o_formato(self):
        self.assertEqual(stmts('escreva("oi")'), ['printf("oi");'])
        self.assertEqual(stmts('escreva("Soma: ", n, "!")'), ['printf("Soma: %d!", n);'])

    def test_escreva_formatos_por_tipo(self):
        self.assertEqual(stmts("escreva(n)"), ['printf("%d", n);'])
        self.assertEqual(stmts("escreva(r)"), ['printf("%.15g", r);'])
        self.assertEqual(stmts("escreva(s)"), ['printf("%s", s);'])
        self.assertEqual(stmts("escreva(b)"), ['printf("%s", b ? "verdadeiro" : "falso");'])

    def test_escreva_expressoes(self):
        self.assertEqual(stmts("escreva(i * 2)"), ['printf("%d", i * 2);'])
        self.assertEqual(stmts("escreva(i / n)"), ['printf("%.15g", (double) i / n);'])
        self.assertEqual(stmts("escreva(i > 1)"),
                         ['printf("%s", i > 1 ? "verdadeiro" : "falso");'])

    def test_escreva_escapa_texto(self):
        self.assertEqual(stmts(r'escreva("100% \"ok\"\n")'), [r'printf("100%% \"ok\"\n");'])
        self.assertEqual(stmts('escreva("??/")'), [r'printf("?\?/");'])

    # ----- controle de fluxo -----
    def test_se_sem_senao(self):
        self.assertEqual(stmts("se i > 0 entao\n n <- 1\nfimse"),
                         ["if (i > 0) {", "    n = 1;", "}"])

    def test_se_com_senao_aninhado(self):
        self.assertEqual(
            stmts("se b entao\n se c entao\n  n <- 1\n senao\n  n <- 2\n fimse\nsenao\n n <- 3\nfimse"),
            ["if (b) {", "    if (c) {", "        n = 1;", "    } else {",
             "        n = 2;", "    }", "} else {", "    n = 3;", "}"])

    def test_parenteses_da_condicao_nao_duplicam(self):
        self.assertEqual(stmts("se (i > 0) entao\nfimse")[0], "if (i > 0) {")

    def test_enquanto(self):
        self.assertEqual(stmts("enquanto i < 10 faca\n i <- i + 1\nfimenquanto"),
                         ["while (i < 10) {", "    i = i + 1;", "}"])

    def test_bloco_vazio(self):
        self.assertEqual(stmts("enquanto b faca\nfimenquanto"), ["while (b) {", "}"])

    def test_para_com_limite_constante(self):
        self.assertEqual(stmts("para i de 1 ate 10 faca\n escreva(i)\nfimpara"),
                         ["for (i = 1; i <= 10; i++) {", '    printf("%d", i);', "}"])

    def test_para_com_limite_variavel_avalia_uma_vez(self):
        self.assertEqual(stmts("para i de 1 ate n faca\n escreva(i)\nfimpara"),
                         ["{", "    int fim_para_1 = n;",
                          "    for (i = 1; i <= fim_para_1; i++) {",
                          '        printf("%d", i);', "    }", "}"])

    def test_variavel_temporaria_nao_colide(self):
        lines = stmts("para i de 1 ate n faca\nfimpara", "var i, n, fim_para_1: inteiro")
        self.assertIn("    int fim_para_2 = n;", lines)

    def test_temporarias_distintas_em_varios_para(self):
        lines = stmts("para i de 1 ate n faca\nfimpara\npara i de 1 ate n faca\nfimpara")
        self.assertIn("    int fim_para_1 = n;", lines)
        self.assertIn("    int fim_para_2 = n;", lines)


# ---------------------------------------------------------------------------
@unittest.skipUnless(CC, "nenhum compilador C encontrado")
class TestIntegracaoComCompilador(unittest.TestCase):
    """Compila o C gerado com -Wall -Wextra -Werror e confere a execução."""

    def test_programa_da_media(self):
        src = TestEstruturaDoArquivo.PROGRAMA_MEDIA
        self.assertEqual(run_c(to_c(src), "8\n6\n"), "Digite duas notasAprovado")
        self.assertEqual(run_c(to_c(src), "4\n5\n"), "Digite duas notasReprovado")

    def test_divisao_real_e_truncamento(self):
        self.assertEqual(run_pt('n <- 7 / 2\nescreva(7 / 2, " ", n)'), "3.5 3")
        self.assertEqual(run_pt('n <- 0 - 2.9\nescreva(n)'), "-2")      # trunca em direção a 0
        self.assertEqual(run_pt('r <- 5\nescreva(r / 2)'), "2.5")

    def test_formato_de_reais(self):
        self.assertEqual(run_pt('escreva(8.0, " ", 7.5, " ", 0.1 + 0.2)'), "8 7.5 0.3")

    def test_variaveis_sao_inicializadas(self):
        self.assertEqual(run_pt('escreva(n, " ", r, " [", s, "] ", b)'), "0 0 [] falso")

    def test_para_inclusivo_e_limite_avaliado_uma_vez(self):
        self.assertEqual(run_pt("para i de 1 ate 5 faca\n escreva(i)\nfimpara"), "12345")
        self.assertEqual(
            run_pt("n <- 3\npara i de 1 ate n faca\n escreva(i)\n n <- n + 1\nfimpara"), "123")
        self.assertEqual(run_pt("para i de 5 ate 1 faca\n escreva(i)\nfimpara"), "")

    def test_enquanto_e_logicos(self):
        corpo = ("n <- 3\nenquanto n > 0 e nao (n == 1) faca\n escreva(n)\n n <- n - 1\n"
                 "fimenquanto\nescreva(n)")
        self.assertEqual(run_pt(corpo), "321")

    def test_leitura_de_texto_com_espacos(self):
        corpo = 'leia(s)\nescreva("[", s, "]")'
        self.assertEqual(run_pt(corpo, stdin="Maria da Silva\n"), "[Maria da Silva]")

    def test_leitura_mista_na_mesma_entrada(self):
        corpo = 'leia(n)\nleia(s)\nleia(r)\nescreva(n, "|", s, "|", r)'
        self.assertEqual(run_pt(corpo, stdin="42\nAna Maria\n3.5\n"), "42|Ana Maria|3.5")

    def test_comparacao_de_textos(self):
        corpo = ('leia(s)\nse s == "admin" entao\n escreva("sim")\nsenao\n escreva("nao")\nfimse')
        self.assertEqual(run_pt(corpo, stdin="admin\n"), "sim")
        self.assertEqual(run_pt(corpo, stdin="outro\n"), "nao")

    def test_leitura_de_logico(self):
        corpo = "leia(b)\nescreva(b)"
        self.assertEqual(run_pt(corpo, stdin="verdadeiro\n"), "verdadeiro")
        self.assertEqual(run_pt(corpo, stdin="falso\n"), "falso")

    def test_texto_literal_muito_longo(self):
        corpo = f's <- "{"a" * 300}"\nescreva(s)'
        self.assertEqual(run_pt(corpo), "a" * 300)

    def test_acentos_e_caracteres_especiais(self):
        self.assertEqual(run_pt(r'escreva("Olá, mundo! 100% \"ok\"\n")'),
                         'Olá, mundo! 100% "ok"\n')

    def test_nomes_reservados_do_c_compilam(self):
        corpo = "int <- 5\nfloat <- int + 1\nmain <- float * 2\nescreva(main)"
        self.assertEqual(run_pt(corpo, "var int, float, main: inteiro"), "12")

    def test_programa_cadastro(self):
        src = '''algoritmo "cadastro"
        var
           nome: caractere
           idade, i: inteiro
           maior: logico
           altura: real
        inicio
           escreva("Nome: ")
           leia(nome)
           escreva("Idade: ")
           leia(idade)
           escreva("Altura: ")
           leia(altura)
           maior <- idade >= 18
           se nome == "admin" entao
              escreva("Bem-vindo, administrador!\\n")
           senao
              escreva("Ola, ", nome, "! Maior de idade: ", maior, "\\n")
           fimse
           para i de 1 ate 3 faca
              escreva(i, " x ", altura, " = ", i * altura, "\\n")
           fimpara
        fimalgoritmo
        '''
        saida = run_c(to_c(src), "Maria Souza\n20\n1.5\n")
        self.assertEqual(saida,
                         "Nome: Idade: Altura: Ola, Maria Souza! Maior de idade: verdadeiro\n"
                         "1 x 1.5 = 1.5\n2 x 1.5 = 3\n3 x 1.5 = 4.5\n")


if __name__ == "__main__":
    unittest.main()
