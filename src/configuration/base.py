from pydantic import BaseModel, Field
from typing import List

class CodeOutput(BaseModel):
    code: str = Field(description="完整可执行 Python 代码")
    scratchpad: str = Field(description="思考过程")


class ReviewOutput(BaseModel):
    approved: bool
    issues: List[str]