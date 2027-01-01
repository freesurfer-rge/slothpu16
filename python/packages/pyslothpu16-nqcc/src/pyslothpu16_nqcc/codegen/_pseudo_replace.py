from typing import get_args

from nqcc.frontend.semantic_analysis import SymbolTable

from ._assembler_ast import (
    AsmBinaryNode,
    AsmFunctionNode,
    AsmInstructionNode,
    AsmLoadWordNode,
    AsmProgramNode,
    AsmSetNode,
    AsmStackNode,
)

FIRST_STACK_OFFSET = 0
STACK_DELTA = 2


class PseudoRegisterReplacer:
    def __init__(self, symbol_table: SymbolTable) -> None:
        self.symbol_table = symbol_table
        self._reset()

    def _reset(self) -> None:
        self.pseudo_map: dict[str, AsmStackNode] = {}
        self.curr_offset = FIRST_STACK_OFFSET

    def update_instruction(self, asm_instr: AsmInstructionNode):
        match asm_instr:
            case AsmBinaryNode():
                raise NotImplementedError("TBD")
            case AsmSetNode() | AsmLoadWordNode():
                return
            case _:
                raise ValueError(f"Unrecognised: {asm_instr}")

    def pseudo_replace_function(self, asm_func: AsmFunctionNode):
        assert isinstance(asm_func, AsmFunctionNode)
        self._reset()

        for instr in asm_func.instructions:
            if isinstance(instr, get_args(AsmInstructionNode)):
                self.update_instruction(instr)
            else:
                pass
        asm_func.stack_size = abs(self.curr_offset)

    def pseudo_replace(self, asm_program: AsmProgramNode):
        assert isinstance(asm_program, AsmProgramNode)

        for defn in asm_program.definitions:
            if isinstance(defn, AsmFunctionNode):
                self.pseudo_replace_function(defn)
