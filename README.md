# Compilador de Portugol

## 🎯 Sobre o projeto

O projeto consiste na aplicação dos fundamentos teóricos e práticos das fases de Análise e Síntese 
para projetar e implementar um Compilador (Transpilador) de Portugol. A ferramenta desenvolvida deverá ler um 
arquivo de código-fonte estruturado em Portugol, validar sua corretude léxica, sintática e semântica, e traduzi-lo 
(gerar código-alvo) para a linguagem C.

## 📄 Documentação

O material da disciplina está em [`docs/Projeto_3a_Nota_Compiladores_UEMA.pdf`](docs/Projeto_3a_Nota_Compiladores_UEMA.pdf).


## 🗂️ Estrutura do repositório

```text
src/
├── errors.py                  # erros do compilador
├── main.py                    # integração das etapas e geração dos arquivos C
├── lexer/                     # tokens e análise léxica
├── parser/                    # gramática, AST e análise sintática
├── semantic/                  # análise semântica e tabela de símbolos
└── codegen/                   # geração do código-alvo em C

examples/                      # programas de exemplo e casos de erro
tests/                         # testes automatizados das etapas do compilador
docs/                          # material e orientações do projeto
result/                        # arquivos C gerados (criada ao executar src.main)
```

## ✨ O que já funciona

- *Lexer:* reconhece palavras reservadas, identificadores, números, textos, operadores e delimitadores. Ignora espaços e comentários // e /* ... */.
- *Parser:* valida a estrutura do programa e constrói uma árvore sintática abstrata (AST).
- *Analisador semântico:* detecta variáveis não declaradas, declarações duplicadas e incompatibilidades de tipos; também valida condições e expressões.
- *Gerador de código:* traduz programas válidos para C, incluindo atribuições, entrada/saída, expressões e estruturas de controle.
- *Diagnósticos:* erros léxicos, sintáticos e semânticos incluem posição no código-fonte.
- *Exemplos:* programas válidos e exemplos com erros para experimentar cada etapa.

## 🧭 Como o código é analisado

```text
Arquivo Portugol
      │
      ▼
 Análise léxica ──► tokens
      │
      ▼
 Análise sintática ──► AST
      │
      ▼
 Análise semântica ──► tabela de símbolos e validações
      │
      ▼
 Geração de código C ──► código-alvo em C
```

## 🧰 Requisitos

- Python *3.10 ou superior*
- O compilador usa apenas a biblioteca padrão do Python; `requirements.txt` está vazio.
- Os testes de integração do código C usam `gcc`, `cc` ou `clang` quando algum deles está disponível. Sem um compilador C, esses testes são ignorados.


## 🚀 Como rodar o projeto

Clone o repositório e entre na pasta:

```bash
git clone https://github.com/pv-Chagas/uema-portugol-compiler-project.git
cd uema-portugol-compiler-project
```

Execute cada etapa a partir da raiz do projeto:

```bash
# Exibe os tokens reconhecidos
python -m src.lexer.lexicon_analyser examples/calcula_media_turma.alg

# Analisa a sintaxe e imprime a AST
python -m src.parser.syntactic_analyser examples/calcula_media_turma.alg

# Faz a análise semântica e exibe a tabela de símbolos
python -m src.semantic.semantic_analyser examples/calcula_media_turma.alg

# Também exibe a AST na saída da análise semântica
python -m src.semantic.semantic_analyser examples/calcula_media_turma.alg --tree

# Analisa todos os exemplos e grava o C dos válidos em result/
python -m src.main

# Executa os testes automatizados
python -m unittest discover -s tests -v
```

No Windows, os mesmos comandos funcionam no PowerShell; se necessário, substitua python por py.

O comando integrado cria a pasta `result/` se ela ainda não existir. Ele processa todos os arquivos `.alg` de `examples/`, grava um arquivo `.c` para cada programa válido e informa erros para os exemplos inválidos. O compilador gera código-fonte C; a compilação desse código em um executável deve ser feita separadamente com um compilador C.

## 📚 Elementos da linguagem reconhecidos

| Categoria | Elementos |
|---|---|
| Tipos primitivos | inteiro, real, caractere (texto; `literal` também é aceito) e logico |
| Comandos | atribuição (<- ou =), leia, escreva |
| Controle de fluxo | se / senao / fimse, enquanto / fimenquanto, para / fimpara |
| Operadores aritméticos | +, -, *, / e sinais unários |
| Comparação e lógica | >, <, >=, <=, ==, !=, e, ou, nao |
| Comentários | // até o fim da linha e /* ... */ |

A gramática de referência está em [src/parser/gramatica.ebnf](src/parser/gramatica.ebnf). Palavras-chave não diferenciam maiúsculas de minúsculas; identificadores aceitam letras ASCII, números e _, mas não podem começar por número.

## ⚠️ Limitações conhecidas

Este é um projeto acadêmico em evolução, não uma implementação completa do Portugol.

* **Vetores:** não há suporte para declarar, indexar ou analisar vetores. A gramática e o analisador semântico trabalham com variáveis escalares.
* **Funções e procedimentos:** não há sintaxe ou análise para declarar, chamar ou validar funções/procedimentos, parâmetros ou valores de retorno.
* **Cobertura de testes:** há testes para lexer, parser, análise semântica/tabela de símbolos e geração de código; outras funcionalidades ainda podem precisar de testes adicionais.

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
