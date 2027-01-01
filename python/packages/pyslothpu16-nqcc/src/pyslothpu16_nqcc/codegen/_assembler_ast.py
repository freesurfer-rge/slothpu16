from typing import Literal, Union

from pydantic import BaseModel, Field


class AsmASTNode(BaseModel):
    node_type: str = Field(frozen=True)
    start_position: int


class AsmRegisterNode(AsmASTNode):
    node_type: Literal["AsmRegisterNode"] = "AsmRegisterNode"
    value: int = Field(ge=0, le=15)


class AsmPseudoRegisterNode(AsmASTNode):
    node_type: Literal["AsmPseudoRegisterNode"] = "AsmPseudoRegisterNode"
    identifier: str


class AsmStackNode(AsmASTNode):
    node_type: Literal["AsmStackNode"] = "AsmStackNode"
    offset: int


AsmOperandNode = Union[AsmRegisterNode, AsmPseudoRegisterNode, AsmStackNode]

# -----------------------------------


class AsmIdentifierByte(AsmASTNode):
    node_type: Literal["AsmIdentifierByte"] = "AsmIdentifierByte"
    label: str
    target_byte: Literal["low", "high"]


class AsmSetNode(AsmASTNode):
    node_type: Literal["AsmSetNode"] = "AsmSetNode"
    value: int | AsmIdentifierByte
    target: AsmOperandNode


class AsmAdd(AsmASTNode):
    node_type: Literal["AsmAdd"] = "AsmAdd"


class AsmSubtract(AsmASTNode):
    node_type: Literal["AsmSubtract"] = "AsmSubtract"


class AsmBarrel(AsmASTNode):
    node_type: Literal["AsmBarrel"] = "AsmBarrel"


AsmBinaryOperator = Union[AsmAdd, AsmSubtract, AsmBarrel]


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


class AsmLoadWordNode(AsmASTNode):
    node_type: Literal["AsmLoadWordNode"] = "AsmLoadWordNode"
    r_address: AsmOperandNode
    r_c: AsmOperandNode


class AsmStoreWordNode(AsmASTNode):
    node_type: Literal["AsmStoreWordNode"] = "AsmStoreWordNode"
    r_address: AsmOperandNode
    r_value: AsmOperandNode


class AsmHaltNode(AsmASTNode):
    node_type: Literal["AsmHaltNode"] = "AsmHaltNode"


class AsmLabelNode(AsmASTNode):
    node_type: Literal["AsmLabelNode"] = "AsmLabelNode"
    identifier: str


AsmInstructionNode = Union[
    AsmBinaryNode,
    AsmBranchZeroNode,
    AsmSetNode,
    AsmLoadWordNode,
    AsmHaltNode,
    AsmStoreWordNode,
    AsmLabelNode,
]


class AsmFunctionNode(AsmASTNode):
    node_type: Literal["AsmFunctionNode"] = "AsmFunctionNode"
    identifier: str
    instructions: list[AsmInstructionNode]
    stack_size: int = Field(ge=0, default=0)
    is_global: bool


class AsmStaticVariableNode(AsmASTNode):
    node_type: Literal["AsmStaticVariableNode"] = "AsmStaticVariableNode"
    identifier: str
    is_global: bool
    init: int


AsmDefinitionNode = Union[AsmFunctionNode, AsmStaticVariableNode]


class AsmProgramNode(AsmASTNode):
    node_type: Literal["AsmFunctionNode"] = "AsmFunctionNode"
    definitions: list[AsmDefinitionNode]
