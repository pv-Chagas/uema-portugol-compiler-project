from src.lexer.lexicon_analyser import Lexer
from src.parser.syntactic_analyser import Parser
from src.semantic.semantic_analyser import SemanticAnalyser
from src.codegen.code_generator import CodeGenerator

def compile_source(source: str) -> str:
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse()
    ast = SemanticAnalyser(ast).analyse()
    return CodeGenerator(ast).generate()