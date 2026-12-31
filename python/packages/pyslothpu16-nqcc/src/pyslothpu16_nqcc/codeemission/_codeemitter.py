import pathlib
from typing import Type

from pyslothpu16_nqcc.codegen import (
    AsmAdd,
    AsmBarrel,
    AsmBinaryNode,
    AsmBinaryOperator,
    AsmBranchZeroNode,
    AsmHaltNode,
    AsmIdentifierByte,
    AsmInstructionNode,
    AsmLabelNode,
    AsmLoadWordNode,
    AsmSetNode,
    AsmStoreWordNode,
)

_BINARY_OP_MAP: dict[Type[AsmBinaryOperator], str] = {AsmAdd: "add", AsmBarrel: "barrel"}


class CodeEmitter:
    def __init__(self):
        self.next_pc: int = 0
        self.instructions: list[AsmInstructionNode] = []
        self.label_locations: dict[str, int] = {}

    def add_instruction(self, instr: AsmInstructionNode) -> None:
        # Add an instruction to the internal list, keeping count
        # of whether it's something for the processor itself
        # or just a label
        assert isinstance(instr, AsmInstructionNode)

        match instr:
            case AsmLabelNode():
                assert instr.identifier not in self.label_locations
                self.label_locations[instr.identifier] = self.next_pc
            case _:
                self.next_pc += 2
        self.instructions.append(instr)

    def append_instruction_list(self, instr_list: list[AsmInstructionNode]) -> None:
        for instr in instr_list:
            self.add_instruction(instr)

    def fixup_labels(self) -> None:
        # Instructions for branching to labels still have the string
        # reference and not the actual program location
        # These are embedded in 'set' nodes
        for instr in self.instructions:
            match instr:
                case AsmSetNode():
                    if isinstance(instr.value, AsmIdentifierByte):
                        address = self.label_locations[instr.value.label]
                        # Modify the union in-place... this is a little ugly
                        if instr.value.target_byte == "low":
                            instr.value = address % 256
                        elif instr.value.target_byte == "high":
                            instr.value = address // 256
                        else:
                            raise ValueError(f"Unrecognised: {instr}")
                case _:
                    pass

    def write_output(self, target_file: pathlib.Path) -> None:
        with open(target_file, "w") as of:
            for instr in self.instructions:
                match instr:
                    case AsmLabelNode():
                        of.write(f"# {instr.identifier}\n")
                    case AsmBinaryNode():
                        opcode = _BINARY_OP_MAP[type(instr.operator)]
                        of.write(
                            f"{opcode} R{instr.r_a.value} R{instr.r_b.value} R{instr.r_c.value}\n"
                        )

                    case AsmLoadWordNode():
                        of.write(f"loadw R{instr.r_address.value} R{instr.r_c.value}\n")

                    case AsmStoreWordNode():
                        of.write(f"storew R{instr.r_address.value} R{instr.r_value.value}\n")

                    case AsmBranchZeroNode():
                        of.write(
                            f"branchzero R{instr.r_address.value} R{instr.r_condition.value}\n"
                        )

                    case AsmSetNode():
                        of.write(f"set {instr.value} R{instr.target.value}\n")

                    case AsmHaltNode():
                        of.write("halt\n")

                    case _:
                        raise ValueError(f"Unrecognised: {instr}")
