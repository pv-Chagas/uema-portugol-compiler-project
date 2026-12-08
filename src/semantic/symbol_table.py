"""
symbol_table.py - Tabela de Símbolos do compilador Portugol.

Guarda, para cada identificador declarado: nome, tipo, escopo e posição da
declaração.
"""

from dataclasses import dataclass
from src.parser.ast_nodes import PortugolType

@dataclass(frozen=True)
class Symbol:
    name: str
    type: PortugolType
    scope: str
    line: int
    column: int

class SymbolTable:
    def __init__(self):
        # pilha de (nome_do_escopo, {nome: Symbol}); o índice 0 é o global
        self._scopes: list[tuple[str, dict[str, Symbol]]] = [("global", {})]

    # -------- ESCOPOS --------
    @property
    def scope_name(self) -> str:
        return self._scopes[-1][0]

    def enter_scope(self, name: str):
        self._scopes.append((name, {}))

    def exit_scope(self):
        if len(self._scopes) == 1:
            raise RuntimeError("O escopo global não pode ser encerrado")
        self._scopes.pop()


    # -------- DECLARAÇÃO E CONSULTA --------
    def declare(self, name: str, type: PortugolType, line: int, column: int) -> Symbol:

        scope, symbols = self._scopes[-1]
        if name in symbols:
            raise ValueError(f"'{name}' já foi declarado no escopo '{scope}'")
        symbol = Symbol(name, type, scope, line, column)
        symbols[name] = symbol
        return symbol

    def lookup_local(self, name: str) -> Symbol | None:
        """
        Procura no escopo atual para detectar duplicidade.
        """
        return self._scopes[-1][1].get(name)

    def lookup(self, name: str) -> Symbol | None:
        """
        Procura do escopo mais interno para o mais externo.
        """
        for _, symbols in reversed(self._scopes):
            if name in symbols:
                return symbols[name]
        return None

    def __contains__(self, name: str) -> bool:
        return self.lookup(name) is not None

    def symbols(self) -> list[Symbol]:
        """
        Todos os símbolos, na ordem de declaração (escopos externos primeiro).
        """
        return [s for _, table in self._scopes for s in table.values()]


    # -------- IMPRIMIR A TABELA --------
    def format_table(self) -> str:
        
        rows = [("Nome", "Tipo", "Escopo", "Linha")]
        rows += [(s.name, s.type.value, s.scope, str(s.line)) for s in self.symbols()]

        widths = [max(len(r[i]) for r in rows) for i in range(4)]
        lines = ["  ".join(cell.ljust(widths[i]) for i, cell in enumerate(r)).rstrip()
                 for r in rows]
        lines.insert(1, "  ".join("-" * w for w in widths))
        return "\n".join(lines)