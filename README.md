# Compiler project for Portugol

## 🎯 Sobre o projeto

O projeto consiste na aplicação dos fundamentos teóricos e práticos das fases de Análise e Síntese 
para projetar e implementar um Compilador (Transpilador) de Portugol. A ferramenta desenvolvida deverá ler um 
arquivo de código-fonte estruturado em Portugol, validar sua corretude léxica, sintática e semântica, e traduzi-lo 
(gerar código-alvo) para a linguagem C.

## 📁 Estrutura do repositório

```
projeto-compilador/
│
├── src/
│   ├── main.py                  # ponto de entrada (CLI)
│   │
│   ├── lexer/                   # Analisador Léxico
│   │   ├── tokens.py            # definição dos tokens (enum/dataclass)
│   │   ├── lexicon_analyser.py  # escaneia o texto → lista de tokens
│   │   └── errors.py            # erros léxicos
│   │
│   ├── parser/                  # Analisador Sintático
│   │   ├── __init__.py
│   │   ├── ast.py               # classes dos nós da AST
│   │   ├── syntactic_analyser.py  # tokens → árvore sintática
│   │   └── errors.py            # erros sintáticos
│   │
│   ├── semantic/                # Análise Semântica
│   │   ├── __init__.py
│   │   ├── semantic_analyser.py # tipos, escopo, declarações
│   │   └── symbol_table.py      # tabela de símbolos
│   │
│   └── codegen/                 # Geração de Código
│       ├── __init__.py
│       ├── code_generator.py    # AST → código alvo
│       └── target.py            # representação do código alvo
│
├── tests/
│   ├── test_lexer.py
│   ├── test_parser.py
│   ├── test_semantic.py
│   └── test_codegen.py
│
├── examples/
│   ├── calcula_media_turma.alg
│   ├── erro_lexico.alg
│   ├── erro_semantico.alg
│   └── erro_sintatico.alg
│
├── README.md
├── requirements.txt
└── .gitignore   
```

## 🛠️ Tecnologias


## 🚀 Como rodar o projeto


## 📚 Documentação do projeto

* **Artigo e Orientações:** Disponível na pasta [`docs`](/docs) deste repositório.

## 👥 Colaboradores

<table>
  <tr>
    <td align="center">
      <a href="https://github.com/pv-Chagas">
        <img src="https://github.com/pv-Chagas.png" width="100px;" alt="Foto de Nome 1"/><br />
        <sub><b>Paulo Chagas</b></sub>
      </a><br />
      <sub>Lexer & Tests</sub>
    </td>
    <td align="center">
      <a href="https://github.com/dannilopaulo">
        <img src="https://github.com/dannilopaulo.png" width="100px;" alt="Foto de Nome 2"/><br />
        <sub><b>Dannilo Paulo</b></sub>
      </a><br />
      <sub>Parser & Tests</sub>
    </td>
    <td align="center">
      <a href="https://github.com/Carlos5489">
        <img src="https://github.com/Carlos5489.png" width="100px;" alt="Foto de Nome 2"/><br />
        <sub><b>Carlos Augusto</b></sub>
      </a><br />
      <sub>Semantic & Codegen</sub>
    </td>
  </tr>
</table>

Curso de Engenharia de Computação – Universidade Estadual do Maranhão (UEMA)
