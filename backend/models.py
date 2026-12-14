from sqlalchemy import Column, Integer, String, Boolean, JSON, ForeignKey, Float
from database import Base

# 用户表：包含学生和管理员
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True) # 学号或管理员账号
    password = Column(String)                          # 密码
    real_name = Column(String)                         # 真实姓名
    is_admin = Column(Boolean, default=False)          # 是否为管理员权限

# 评价项目表（动态规则引擎）
class EvaluationItem(Base):
    __tablename__ = "evaluation_items"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String)       # 所属大类
    name = Column(String)           # 项目名称
    input_type = Column(String)     # 前端输入类型 ('select', 'manual', 'matrix')
    config = Column(JSON)           # 存放计分规则的 JSON 数据

# 填报记录表
class Record(Base):
    __tablename__ = "records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)           # 谁填报的（存学号标识）
    item_id = Column(Integer, ForeignKey("evaluation_items.id")) # 填报的项目
    student_data = Column(JSON)                    # 学生填写的原始选项参数
    calculated_score = Column(Float, default=0.0)  # 后端防篡改核算后的最终分数
    proof_url = Column(String, nullable=True)      # 佐证材料路径
    status = Column(String, default="pending")     # 审核状态