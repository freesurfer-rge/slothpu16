import pathlib
from typing import Type

from nqcc.frontend.semantic_analysis import SymbolTable

from .codegen import (
    RBP,
    RSP,
    AsmAdd,
    AsmBarrel,
    AsmBinaryNode,
    AsmBinaryOperator,
    AsmBranchZeroNode,
    AsmFunctionNode,
    AsmHaltNode,
    AsmIdentifierByte,
    AsmInstructionNode,
    AsmLabelNode,
    AsmLoadWordNode,
    AsmProgramNode,
    AsmRegisterNode,
    AsmSetNode,
    AsmStoreWordNode,
)

_BINARY_OP_MAP: dict[Type[AsmBinaryOperator], str] = {AsmAdd: "add", AsmBarrel: "barrel"}

FINAL_HALT = "final_program_halt"

ASSEMBLY_EXTENSION = ".slothpu16"


class CodeEmitter:
    def __init__(self):
        self.next_pc: int = 0
        self.instructions: list[AsmInstructionNode] = []
        self.label_locations: dict[str, int] = {}

    def add_instruction(self, instr: AsmInstructionNode) -> None:
        assert isinstance(instr, AsmInstructionNode)

        match instr:
            case AsmLabelNode():
                assert instr.identifier not in self.label_locations
                self.label_locations[instr.identifier] = self.next_pc
            case _:
                self.next_pc += 2
        self.instructions.append(instr)

    def fixup_labels(self) -> None:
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
        assert not target_file.exists(), f"File {target_file} exists!"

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


def _store_int_in_register(target: AsmRegisterNode, value: int) -> list[AsmInstructionNode]:
    assert value >= 0 and value < 65536
    assert target.value > 2

    r0 = AsmRegisterNode(start_position=0, value=0)
    r1 = AsmRegisterNode(start_position=0, value=1)
    r2 = AsmRegisterNode(start_position=0, value=2)

    hi, lo = divmod(value, 256)

    result: list[AsmInstructionNode] = []
    result.append(AsmSetNode(start_position=0, value=hi, target=r0))
    result.append(AsmSetNode(start_position=0, value=lo, target=r1))
    result.append(AsmSetNode(start_position=0, value=8, target=r2))
    result.append(
        AsmBinaryNode(
            start_position=0, operator=AsmBarrel(start_position=0), r_a=r0, r_b=r2, r_c=r0
        )
    )
    result.append(
        AsmBinaryNode(
            start_position=0, operator=AsmAdd(start_position=0), r_a=r0, r_b=r1, r_c=target
        )
    )

    return result


def _store_ref_in_register(target: AsmRegisterNode, label: str) -> list[AsmInstructionNode]:
    assert target.value > 2

    r0 = AsmRegisterNode(start_position=0, value=0)
    r1 = AsmRegisterNode(start_position=0, value=1)
    r2 = AsmRegisterNode(start_position=0, value=2)
    result: list[AsmInstructionNode] = []

    result.append(
        AsmSetNode(
            start_position=0,
            value=AsmIdentifierByte(start_position=0, label=label, target_byte="high"),
            target=r0,
        )
    )
    result.append(
        AsmSetNode(
            start_position=0,
            value=AsmIdentifierByte(start_position=0, label=label, target_byte="low"),
            target=r1,
        )
    )
    result.append(
        AsmBinaryNode(
            start_position=0, operator=AsmBarrel(start_position=0), r_a=r0, r_b=r2, r_c=r0
        )
    )
    result.append(
        AsmBinaryNode(
            start_position=0, operator=AsmAdd(start_position=0), r_a=r0, r_b=r1, r_c=target
        )
    )

    return result


def flatten_program(asm_prog: AsmProgramNode, symbol_table: SymbolTable) -> CodeEmitter:
    result = CodeEmitter()

    # Preamble

    r12 = AsmRegisterNode(start_position=0, value=12)
    r13 = AsmRegisterNode(start_position=0, value=13)

    rsp = AsmRegisterNode(start_position=0, value=RSP)
    rbp = AsmRegisterNode(start_position=0, value=RBP)

    # Set up RSP and RBP
    for instr in _store_int_in_register(rsp, 65532):
        result.add_instruction(instr)
    for instr in _store_int_in_register(rbp, 65534):
        result.add_instruction(instr)

    # Set r13 to be zero
    result.add_instruction(AsmSetNode(start_position=0, value=0, target=r13))

    # Make sure that the value pointed to by RBP is zero
    result.add_instruction(AsmStoreWordNode(start_position=0, r_address=rbp, r_value=r13))

    # Prepare the value pointed to by RSP
    for instr in _store_ref_in_register(r12, FINAL_HALT):
        result.add_instruction(instr)
    result.add_instruction(AsmStoreWordNode(start_position=0, r_address=rsp, r_value=r12))

    # Now call 'main'
    for instr in _store_ref_in_register(r12, "main"):
        result.add_instruction(instr)
    result.add_instruction(AsmBranchZeroNode(start_position=0, r_address=r12, r_condition=r13))

    # And halt
    result.add_instruction(AsmLabelNode(start_position=0, identifier=FINAL_HALT))
    result.add_instruction(AsmHaltNode(start_position=0))

    # Now, all the program code
    for defn in asm_prog.definitions:
        match defn:
            case AsmFunctionNode():
                result.add_instruction(
                    AsmLabelNode(start_position=defn.start_position, identifier=defn.identifier)
                )
                for instr in defn.instructions:
                    result.add_instruction(instr)
            case _:
                raise ValueError("Only AsmFunctionNode supported")

    return result


def emit_assembler(
    asm_ast: AsmProgramNode, symbol_table: SymbolTable, *, working_dir: pathlib.Path, file_stem: str
) -> pathlib.Path:
    assert working_dir.exists(), f"Unable to find working directory {working_dir}"

    code_emitter = flatten_program(asm_ast, symbol_table)

    code_emitter.fixup_labels()

    output_file = file_stem + ASSEMBLY_EXTENSION
    output_path = working_dir / output_file

    code_emitter.write_output(output_path)

    return working_dir
