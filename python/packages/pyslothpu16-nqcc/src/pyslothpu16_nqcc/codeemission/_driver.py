import pathlib

from nqcc.frontend.semantic_analysis import SymbolTable

from pyslothpu16_nqcc.codegen import (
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

from ._codeemitter import CodeEmitter

FINAL_HALT = "final_program_halt"


def _store_int_in_register(target: AsmRegisterNode, value: int) -> list[AsmInstructionNode]:
    # Code required to get a two byte integer into the designated register
    # Since we can only SET a single byte, have to shift and add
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
    # Similar to _store_int_in_register, but we don't know the actual
    # value. So have the SET instructions reference the high and low
    # bytes of the desired label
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
    result.append_instruction_list(_store_int_in_register(rsp, 65532))
    result.append_instruction_list(_store_int_in_register(rbp, 65534))

    # Set r13 to be zero
    result.add_instruction(AsmSetNode(start_position=0, value=0, target=r13))

    # Make sure that the value pointed to by RBP is zero
    result.add_instruction(AsmStoreWordNode(start_position=0, r_address=rbp, r_value=r13))

    # Prepare the value pointed to by RSP
    result.append_instruction_list(_store_ref_in_register(r12, FINAL_HALT))
    result.add_instruction(AsmStoreWordNode(start_position=0, r_address=rsp, r_value=r12))

    # Now call 'main'
    result.append_instruction_list(_store_ref_in_register(r12, "main"))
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
                result.append_instruction_list(defn.instructions)
            case _:
                raise ValueError("Only AsmFunctionNode supported")

    return result


def emit_assembler(
    asm_ast: AsmProgramNode, symbol_table: SymbolTable, *, target_output: pathlib.Path
) -> None:
    code_emitter = flatten_program(asm_ast, symbol_table)

    code_emitter.fixup_labels()

    code_emitter.write_output(target_output)
