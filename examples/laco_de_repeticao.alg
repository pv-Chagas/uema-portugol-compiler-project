algoritmo "laco_de_repeticao"
var
    parada, valor: inteiro
    metade: real
inicio
    parada <- 10
    valor <- 1
    metade <- valor / 2.0

    enquanto (valor < parada) faca
        escreva("Valor: ")
        escreva(valor)
        
        escreva("\n")

        escreva("Metade de valor: ")
        escreva(metade)

        escreva("\n")

        valor <- valor + 1
        metade <- valor / 2.0
    fimenquanto
fimalgoritmo