# Compiler project for Portugol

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
├── main.py                    # ponto de integração planejado
├── lexer/                     # tokens e análise léxica
├── parser/                    # gramática, AST e análise sintática
├── semantic/                  # análise semântica e tabela de símbolos
└── codegen/                   # geração do código-alvo em C

examples/                      # programas de exemplo e casos de erro
tests/                         # estrutura reservada para testes
docs/                          # material e orientações do projeto
```

## ✨ O que já funciona

- *Lexer:* reconhece palavras reservadas, identificadores, números, textos, operadores e delimitadores. Ignora espaços e comentários // e /* ... */.
- *Parser:* valida a estrutura do programa e constrói uma árvore sintática abstrata (AST).
- *Analisador semântico:* detecta variáveis não declaradas, declarações duplicadas e incompatibilidades de tipos; também valida condições e expressões.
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
- Nenhuma dependência externa é necessária no momento. O arquivo requirements.txt está vazio.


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

# Gera o código-alvo em C em uma pasta dedicada (result/)
python -m src.main
```

No Windows, os mesmos comandos funcionam no PowerShell; se necessário, substitua python por py.

> *Estado do projeto:* as etapas podem ser executadas separadamente. A geração de C e o comando integrado src/main.py ainda não estão prontos; portanto, não há executável ou arquivo C gerado pelo compilador neste momento.

## 📚 Elementos da linguagem reconhecidos

| Categoria | Elementos |
|---|---|
| Tipos primitivos | inteiro, real, caractere (texto) e logico |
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
* **Geração de código:** a tradução para C ainda não está implementada/integrada; por enquanto, o projeto analisa o programa e pode exibir sua AST e tabela de símbolos.
* **Testes automatizados:** os arquivos em `tests/` ainda são espaços reservados; cobertura automatizada está pendente.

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
