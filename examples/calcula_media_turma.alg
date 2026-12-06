algoritmo "calculo_media_turma"
var
    quantidade, i: inteiro
    nota1, nota2, media: real
    nome_aluno: caractere
    aprovado: logico
inicio
    escreva("Digite a quantidade de alunos: ")
    leia(quantidade)

    para i de 1 ate quantidade faca
        escreva("Nome do aluno: ")
        leia(nome_aluno)
        escreva("Digite a primeira nota: ")
        leia(nota1)
        escreva("Digite a segunda nota: ")
        leia(nota2)

        media <- (nota1 + nota2) / 2.0

        se (media >= 7.0 e nao (nota1 < 0 ou nota2 < 0)) entao
            aprovado <- verdadeiro
            escreva("Aprovado com media: ")
            escreva(media)
        senao
            aprovado <- falso
            escreva("Reprovado com media: ")
            escreva(media)
        fimse
    fimpara // Nota: substitua por 'fimpara' se usar o laço 'para' acima
fimalgoritmo