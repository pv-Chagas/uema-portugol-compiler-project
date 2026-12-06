class LexicalError(Exception):
    """
    Erro encontrado na análise léxica (caractere inválido, string não
    terminada, comentário de bloco não terminado, número malformado...).
    """

    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def __str__(self):
        return f"Erro léxico (linha {self.line}, coluna {self.column}): {self.message}"