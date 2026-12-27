from typing import Literal, Union

from pydantic import BaseModel, Field


class AsmASTNode(BaseModel):
    node_type: str = Field(frozen=True)
    start_position: int

class AsmRegisterNode(AsmASTNode):
    node_type: Literal["AsmRegisterNode"] = "AsmRegisterNode"
    value: int = Field(min=0, max=15)

AsmOperandNode = Union[AsmRegisterNode]

# -----------------------------------

class AsmIdentifierByte(AsmASTNode):
    node_type: Literal["AsmIdentifierByte"] = "AsmIdentifierByte"
    label: str
    target_byte: Literal["low", "high"]

class AsmSetNode(AsmASTNode):
    node_type: Literal["AsmSetNode"] = "AsmSetNode"
    value: int | AsmIdentifierByte


class AsmAdd(AsmASTNode):
    node_type: Literal["AsmAdd"] = "AsmAdd"


class AsmSubtract(AsmASTNode):
    node_type: Literal["AsmSubtract"] = "AsmSubtract"


AsmBinaryOperator = Union[
    AsmAdd,
    AsmSubtract
]

class AsmBinaryNode(AsmASTNode):
    node_type: Literal["AsmBinaryNode"] = "AsmBinaryNode"
    operator: AsmBinaryOperator
    r_a: AsmOperandNode
    r_b: AsmOperandNode
    r_c: AsmOperandNode

class AsmBranchZeroNode(AsmASTNode):
    node_type: Literal["AsmBranchZeroNode"] = "AsmBranchZeroNode"
    r_address: AsmOperandNode
    r_condition: AsmOperandNode