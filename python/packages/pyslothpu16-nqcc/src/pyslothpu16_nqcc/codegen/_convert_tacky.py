from typing import Type

from nqcc.frontend.tacky import (
    TackyAdd,
    TackyBinaryOperator,
    TackyConstantIntNode,
    TackyFunctionNode,
    TackyInstruction,
    TackyProgramNode,
    TackyReturnNode,
    TackyStaticVariableNode,
    TackySubtract,
    TackyValue,
    TackyVarNode,
)

from ._assembler_ast import (
    AsmAdd,
    AsmBarrel,
    AsmBinaryNode,
    AsmBranchZeroNode,
    AsmDefinitionNode,
    AsmFunctionNode,
    AsmInstructionNode,
    AsmLoadWordNode,
    AsmOperandNode,
    AsmProgramNode,
    AsmRegisterNode,
    AsmSetNode,
    AsmSubtract,
)

_BINARY_OPERATOR_MAP: dict[Type[TackyBinaryOperator], Type] = {
    TackyAdd: AsmAdd,
    TackySubtract: AsmSubtract,
}

_RETURN_REGISTER = 13
_RSP = 14
_RBP = 15


def convert_tacky_operand(
    tacky_value: TackyValue, *, instrs: list[AsmInstructionNode], target_register: int
) -> AsmOperandNode:
    sp = tacky_value.start_position
    match tacky_value:
        case TackyConstantIntNode():
            assert tacky_value.value >= 0, tacky_value.value < 65536
            target = AsmRegisterNode(start_position=sp, value=target_register)
            if tacky_value.value < 256:
                set_instr = AsmSetNode(start_position=sp, value=tacky_value.value, target=target)
                instrs.append(set_instr)
            else:
                hi, lo = divmod(tacky_value.value, 256)
                r3 = AsmRegisterNode(start_position=sp, value=3)
                r4 = AsmRegisterNode(start_position=sp, value=4)
                # Set the high byte and rotate by 8 bits
                instrs.append(AsmSetNode(start_position=sp, value=hi, target=r3))
                instrs.append(AsmSetNode(start_position=sp, value=8, target=r4))
                instrs.append(
                    AsmBinaryNode(
                        start_position=sp,
                        operator=AsmBarrel(start_position=sp),
                        r_a=r3,
                        r_b=r4,
                        r_c=r3,
                    )
                )
                # Set the low byte
                instrs.append(AsmSetNode(start_position=sp, value=lo, target=r4))
                # Combine into the final
                instrs.append(
                    AsmBinaryNode(
                        start_position=sp,
                        operator=AsmAdd(start_position=sp),
                        r_a=r3,
                        r_b=r4,
                        r_c=target,
                    )
                )
            return target
        case TackyVarNode():
            raise NotImplementedError("TBD")
        case _:
            raise ValueError(f"Unrecognised: {tacky_value}")


def convert_tacky_instruction(tacky_instruction: TackyInstruction) -> list[AsmInstructionNode]:
    sp = tacky_instruction.start_position
    instrs: list[AsmInstructionNode] = []
    match tacky_instruction:
        case TackyReturnNode():
            # Get the return value into R13
            _ = convert_tacky_operand(
                tacky_instruction.value, instrs=instrs, target_register=_RETURN_REGISTER
            )
            rsp = AsmRegisterNode(start_position=sp, value=_RSP)
            rbp = AsmRegisterNode(start_position=sp, value=_RBP)

            r0 = AsmRegisterNode(start_position=sp, value=0)
            r2 = AsmRegisterNode(start_position=sp, value=2)

            r8 = AsmRegisterNode(start_position=sp, value=8)

            # The memory location at rbp is the value of rbp for the caller's stackframe
            # If we had no function arguments, then the original value of rsp was two
            # 'above' this, and that memory location was the caller's return address

            # Start by copying the return address (pointed to by rsp) into r8
            instrs.append(AsmLoadWordNode(start_position=sp, r_address=rsp, r_c=r8))

            # Load the value '2' into r2, since we need to fiddle around with addresses
            instrs.append(AsmSetNode(start_position=sp, value=2, target=r2))

            # The top of the caller stack frame should be 2 above the current rbp value
            # (probably assuming no arguments....)
            instrs.append(
                AsmBinaryNode(
                    start_position=sp, operator=AsmAdd(start_position=sp), r_a=rbp, r_b=r2, r_c=rsp
                )
            )
            # Now update the base pointer to that of the caller
            instrs.append(AsmLoadWordNode(start_position=sp, r_address=rbp, r_c=rbp))

            # Load the value 0 into r0, since we want an unconditional branch to the caller
            instrs.append(AsmSetNode(start_position=sp, value=0, target=r0))

            # Now branch back to the caller
            instrs.append(AsmBranchZeroNode(start_position=sp, r_address=r8, r_condition=r0))
        case _:
            raise ValueError(f"Unrecognised: {tacky_instruction}")

    return instrs


def convert_tacky_function(tacky_function: TackyFunctionNode) -> AsmFunctionNode:
    assert isinstance(tacky_function, TackyFunctionNode)
    # sp = tacky_function.start_position

    asm_instructions: list[AsmInstructionNode] = []

    assert len(tacky_function.params) == 0, "Function parameters not yet supported"

    for instr in tacky_function.instructions:
        asm = convert_tacky_instruction(instr)
        asm_instructions += asm

    return AsmFunctionNode(
        start_position=tacky_function.start_position,
        identifier=tacky_function.identifier,
        instructions=asm_instructions,
        is_global=tacky_function.is_global,
    )


def convert_tacky_program(tacky_program: TackyProgramNode) -> AsmProgramNode:
    assert isinstance(tacky_program, TackyProgramNode)

    asm_defs: list[AsmDefinitionNode] = []
    for definition in tacky_program.definitions:
        match definition:
            case TackyFunctionNode():
                func = convert_tacky_function(definition)
                asm_defs.append(func)
            case TackyStaticVariableNode():
                # var = convert_tacky_static_variable(definition)
                # asm_defs.append(var)
                raise ValueError("Static variables not yet supported")
            case _:
                raise ValueError(f"Unrecognised: {definition}")

    return AsmProgramNode(start_position=tacky_program.start_position, definitions=asm_defs)
