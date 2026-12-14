from pydantic import BaseModel
from typing import Any, Dict, Optional

class UserCreate(BaseModel):
    username: str
    password: str
    real_name: str
    is_admin: bool = False

class RecordCreate(BaseModel):
    user_id: str
    item_id: int
    student_data: Dict[str, Any]
    proof_url: Optional[str] = None

class RecordResponse(BaseModel):
    id: int
    user_id: str
    item_id: int
    student_data: Dict[str, Any]
    calculated_score: float
    proof_url: Optional[str] = None
    status: str
    class Config:
        from_attributes = True

class EvaluationItemCreate(BaseModel):
    category: str
    name: str
    input_type: str
    config: Dict[str, Any]

class EvaluationItemResponse(BaseModel):
    id: int
    category: str
    name: str
    input_type: str
    config: Dict[str, Any]
    class Config:
        from_attributes = True

class StatusUpdate(BaseModel):
    status: str

# 本次新增：管理员强制修改分数的接收格式
class AdminUpdateRecord(BaseModel):
    calculated_score: float
    status: str = "approved"