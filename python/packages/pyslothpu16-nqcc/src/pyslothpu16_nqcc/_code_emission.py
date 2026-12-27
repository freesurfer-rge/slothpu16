import pathlib

from nqcc.frontend.semantic_analysis import SymbolTable

from .codegen import (
    RBP,
    RSP,
    AsmAdd,
    AsmBarrel,
    AsmBinaryNode,
    AsmBranchZeroNode,
    AsmFunctionNode,
    AsmHaltNode,
    AsmIdentifierByte,
    AsmInstructionNode,
    AsmLabelNode,
    AsmProgramNode,
    AsmRegisterNode,
    AsmSetNode,
    AsmStoreWordNode,
)

FINAL_HALT = "final_program_halt"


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


def flatten_program(
    asm_prog: AsmProgramNode, symbol_table: SymbolTable
) -> list[AsmInstructionNode]:
    result: list[AsmInstructionNode] = []

    # Preamble

    r12 = AsmRegisterNode(start_position=0, value=12)
    r13 = AsmRegisterNode(start_position=0, value=13)

    rsp = AsmRegisterNode(start_position=0, value=RSP)
    rbp = AsmRegisterNode(start_position=0, value=RBP)

    # Set up RSP and RBP
    result += _store_int_in_register(rsp, 65532)
    result += _store_int_in_register(rbp, 65534)

    # Set r13 to be zero
    result.append(AsmSetNode(start_position=0, value=0, target=r13))

    # Make sure that the value pointed to by RBP is zero
    result.append(AsmStoreWordNode(start_position=0, r_address=rbp, r_value=r13))

    # Prepare the value pointed to by RSP
    result += _store_ref_in_register(r12, FINAL_HALT)
    result.append(AsmStoreWordNode(start_position=0, r_address=rsp, r_value=r12))

    # Now call 'main'
    result += _store_ref_in_register(r12, "main")
    result.append(AsmBranchZeroNode(start_position=0, r_address=r12, r_condition=r13))

    # And halt
    result.append(AsmLabelNode(start_position=0, identifier=FINAL_HALT))
    result.append(AsmHaltNode(start_position=0))

    # Now, all the program code
    for defn in asm_prog.definitions:
        match defn:
            case AsmFunctionNode():
                result.append(
                    AsmLabelNode(start_position=defn.start_position, identifier=defn.identifier)
                )
                result += defn.instructions
            case _:
                raise ValueError("Only AsmFunctionNode supported")

    return result


def emit_assembler(
    asm_ast: AsmProgramNode, symbol_table: SymbolTable, *, working_dir: pathlib.Path, file_stem: str
) -> pathlib.Path:
    assert working_dir.exists(), f"Unable to find working directory {working_dir}"

    flattened_asm = flatten_program(asm_ast, symbol_table)

    return working_dir
