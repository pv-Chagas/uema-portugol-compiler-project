"""
Executar:  python -m src.main
"""

from pathlib import Path

from src.lexer.lexicon_analyser import Lexer
from src.parser.syntactic_analyser import Parser
from src.semantic.semantic_analyser import SemanticAnalyzer
from src.codegen.code_generator import CodeGenerator

def compile_source(source: str) -> str:
    lexer = Lexer(source)
    tokens = lexer.tokenize()

    if lexer.errors:
        raise ValueError(lexer.errors)

    ast = Parser(tokens).parse()

    errors = SemanticAnalyzer().analyze(ast)

    if errors:
        raise ValueError([str(e) for e in errors])

    return CodeGenerator().generate(ast)


def main():
    projeto = Path(__file__).parent.parent
    pasta_exemplos = projeto / "examples"
    pasta_result = projeto / "result"
    
    pasta_result.mkdir(parents=True, exist_ok=True)

    arquivos_alg = list(pasta_exemplos.glob("*.alg"))

    if not arquivos_alg:
        print(f"Nenhum arquivo .alg encontrado em: {pasta_exemplos}")
        return


    for arquivo in arquivos_alg:
        source = arquivo.read_text(encoding="utf-8")

        try:
            codigo_c = compile_source(source)

            arquivo_c = pasta_result / f"{arquivo.stem}.c"
            arquivo_c.write_text(codigo_c, encoding="utf-8")

            print(f"Compilação concluída!")
            print(f"Arquivo C gerado: {arquivo_c}")

        except Exception as erro:
            print(f"Erro na compilação: {erro}")


if __name__ == "__main__":
    main()