from fastapi import FastAPI, Depends, HTTPException
import json
import os
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pydantic import BaseModel
from typing import Optional
import time
import random
import string
import models, schemas
from database import engine, get_db, SessionLocal
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
import pandas as pd
import io
import urllib.parse
from fastapi.responses import StreamingResponse
import shutil
from fastapi import UploadFile, File
models.Base.metadata.create_all(bind=engine)
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def init_db_data():
    db = SessionLocal()
    if db.query(models.User).count() == 0:
        db.add(models.User(username="admin", password="123", real_name="超级管理员", is_admin=True))
        #db.add(models.User(username="2501", password="123", real_name="王梓鑫", is_admin=False))
        db.commit()
    if db.query(models.EvaluationItem).count() == 0:
        initial_items = [
            {"category": "（一）思想道德素质", "name": "志愿服务与公益劳动", "input_type": "select", "config": {"options": [{"label": "不少于7小时(5分)", "score": 5}, {"label": "未参加(0分)", "score": 0}]}},
            {"category": "附加分专区", "name": "高水平学科竞赛", "input_type": "matrix", "config": {"base_scores": {"特等奖": 30, "一等奖": 20}, "level_coeffs": {"国家级": 1, "省级": 0.5}, "rank_coeffs": {"1": 1, "2": 0.6}}}
        ]
        for item in initial_items: db.add(models.EvaluationItem(**item))
        db.commit()
    db.close()

class LoginData(BaseModel):
    username: str
    password: str
# 临时内存存储授权码，格式：{"A8B9C2": 过期时间戳}
auth_codes = {}

class AuthCodeReq(BaseModel):
    expires_in: int = 60
# === 系统填报开关状态持久化 ===
STATUS_FILE = "system_status.json"

def get_system_status():
    if not os.path.exists(STATUS_FILE):
        return True # 默认开启
    with open(STATUS_FILE, "r", encoding="utf-8") as f:
        return json.load(f).get("is_open", True)

def set_system_status(is_open: bool):
    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        json.dump({"is_open": is_open}, f)

class SystemStatusReq(BaseModel):
    is_open: bool
    current_user: str

@app.get("/system_status")
def read_system_status():
    return {"is_open": get_system_status()}

@app.post("/system_status")
def update_system_status(req: SystemStatusReq):
    if req.current_user != 'admin':
        raise HTTPException(status_code=403, detail="仅超级管理员可操作！")
    set_system_status(req.is_open)
    return {"msg": "操作成功"}
@app.post("/generate_auth_code")
def generate_auth_code(req: AuthCodeReq, db: Session = Depends(get_db)):
    # 随机生成 6 位包含大写字母和数字的授权码
    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    auth_codes[code] = time.time() + req.expires_in
    return {"code": code, "expires_in": req.expires_in}
@app.post("/login")
def login(data: LoginData, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == data.username, models.User.password == data.password).first()
    if not user: raise HTTPException(status_code=400, detail="账号或密码错误")
    return {"username": user.username, "real_name": user.real_name, "role": "admin" if user.is_admin else "student"}

@app.get("/users")
def get_users(db: Session = Depends(get_db)): return db.query(models.User).all()
# 【本次新增】一键导出完美适配学校系统的 Excel 报表
@app.get("/export_excel")
def export_school_excel(db: Session = Depends(get_db)):
    # 1. 获取所有普通学生、考核细则模块、以及所有【已通过】的打分记录
    users = db.query(models.User).filter(models.User.is_admin == False).all()
    items = db.query(models.EvaluationItem).all()
    records = db.query(models.Record).filter(models.Record.status == 'approved').all()
    
    # 建立一个记录字典，格式：{(学号, 项目ID): 分数}，查找速度飞快
    record_dict = {(r.user_id, r.item_id): r.calculated_score for r in records}
    
    # 2. 拼装宽表数据：第一行严格复刻学校官方要求的提示语！
    data_list = []
    hint_row = {"学号": "导入前请确认导入模板与指标库是否一致，并删除本行", "姓名": ""}
    for item in items:
        hint_row[item.name] = "" # 后面的项目列全留空
    data_list.append(hint_row)
    
    # 3. 循环填入学生数据
    for u in users:
        row = {
            "学号": u.username,
            "姓名": u.real_name
        }
        # 动态根据当前系统里的考核项目生成列，并填入该学生分数
        for item in items:
            # 如果没查到该项得分，默认填 0
            row[item.name] = record_dict.get((u.username, item.id), 0)
            
        data_list.append(row)
        
    # 4. 使用 pandas 瞬间转成数据框并写入内存 Excel
    df = pd.DataFrame(data_list)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Sheet1')
        
    output.seek(0)
    
    # 5. 打包成真实文件流发送给浏览器下载
    filename = urllib.parse.quote("综评系统导出(对接学校).xlsx")
    headers = {
        "Content-Disposition": f"attachment; filename*=utf-8''{filename}"
    }
    return StreamingResponse(output, headers=headers, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
@app.post("/users")
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.username == user.username).first():
        raise HTTPException(status_code=400, detail="学号已存在")
    db.add(models.User(**user.model_dump()))
    db.commit()
    return {"msg": "创建成功"}

# 【本次新增】批量导入账号的专属接口
@app.post("/users/bulk")
def create_users_bulk(users: List[schemas.UserCreate], db: Session = Depends(get_db)):
    added_count = 0
    for user in users:
        # 只有当学号不存在时才添加，避免覆盖或报错
        if not db.query(models.User).filter(models.User.username == user.username).first():
            db.add(models.User(**user.model_dump()))
            added_count += 1
    db.commit()
    return {"msg": f"批量操作完成！成功导入 {added_count} 个全新账号。"}

class PassUpdate(BaseModel):
    new_password: str

@app.put("/users/{username}/password")
def update_password(username: str, data: PassUpdate, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == username).first()
    user.password = data.new_password
    db.commit()
    return {"msg": "密码已修改"}

@app.get("/items/", response_model=List[schemas.EvaluationItemResponse])
def get_items(db: Session = Depends(get_db)): return db.query(models.EvaluationItem).all()
# 【本次新增】：管理员删除指定的评价细则模块
@app.delete("/items/{item_id}")
def delete_evaluation_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(models.EvaluationItem).filter(models.EvaluationItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="该细则项目不存在")
    
    # 顺便把关联的学生填报记录也清掉，防止数据库残留“僵尸数据”
    db.query(models.Record).filter(models.Record.item_id == item_id).delete()
    
    db.delete(item)
    db.commit()
    return {"msg": "细则模块已成功删除"}
@app.post("/items/", response_model=schemas.EvaluationItemResponse)
def create_evaluation_item(item: schemas.EvaluationItemCreate, db: Session = Depends(get_db)):
    db_item = models.EvaluationItem(**item.model_dump())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

@app.post("/records/", response_model=schemas.RecordResponse)
def create_record(record: schemas.RecordCreate, db: Session = Depends(get_db)):
    # 【本次新增】：验证系统是否开放
    if not get_system_status():
        raise HTTPException(status_code=403, detail="填报通道已关闭，当前仅供查看，无法修改或提交！")
    
    # ... 下面原本的逻辑保持不动 ...
    item = db.query(models.EvaluationItem).filter(models.EvaluationItem.id == record.item_id).first()
    
    sd = record.student_data
    # 【本次新增】：自动注入提交时间
    sd["submit_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    config, final_score = item.config, 0.0
    # ... 下面的代码保持原样完全不动 ...
    
    if item.input_type == "select":
        final_score = next((float(o["score"]) for o in config.get("options", []) if o["label"] == sd.get("label")), 0.0)
    elif item.input_type == "matrix":
        final_score = float(config["base_scores"].get(sd.get("award"), 0)) * float(config["level_coeffs"].get(sd.get("level"), 0)) * float(config["rank_coeffs"].get(str(sd.get("rank")), 0))
    elif item.input_type == "manual":
        final_score = min(float(sd.get("score", 0)), float(config.get("max_score", 0)))
    
    existing_record = db.query(models.Record).filter(models.Record.user_id == record.user_id, models.Record.item_id == record.item_id).first()
    if existing_record:
        existing_record.student_data = sd
        existing_record.calculated_score = final_score
        existing_record.status = "pending"
        if record.proof_url: existing_record.proof_url = record.proof_url
        db_rec = existing_record
    else:
        db_rec = models.Record(user_id=record.user_id, item_id=record.item_id, student_data=sd, calculated_score=final_score, proof_url=record.proof_url)
        db.add(db_rec)
        
    db.commit()
    db.refresh(db_rec)
    return db_rec

@app.get("/records/all")
def get_all_records(db: Session = Depends(get_db)): return db.query(models.Record).all()

@app.get("/records/student/{username}")
def get_student_records(username: str, db: Session = Depends(get_db)):
    records = db.query(models.Record).filter(models.Record.user_id == username).all()
    # 强制把 None 转为 0，防止 sum() 崩溃
    total_score = sum((r.calculated_score or 0) for r in records if r.status != 'rejected')
    return {
        "records": records,
        "total_score": total_score
    }
class AdminUpdatePayload(BaseModel):
    calculated_score: float
    status: str
    reject_reason: Optional[str] = None
    audited_by: Optional[str] = None

# 1. 升级版：带审核人和驳回理由的更新接口
class AdminUpdatePayload(BaseModel):
    calculated_score: float
    status: str
    reject_reason: Optional[str] = None
    audited_by: Optional[str] = None
    auth_code: Optional[str] = None
    current_user: Optional[str] = None

@app.put("/records/{record_id}/admin_update")
def admin_update_record(record_id: int, payload: AdminUpdatePayload, db: Session = Depends(get_db)):
    record = db.query(models.Record).filter(models.Record.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404)
    
    # --- 【本次新增】：风控级授权码校验 ---
    # 如果材料已经审过了（非pending状态），且当前操作人不是超级管理员，就强制验码
    if record.status != 'pending' and payload.current_user != 'admin':
        code = payload.auth_code
        if not code or code not in auth_codes:
            raise HTTPException(status_code=403, detail="授权码无效或未填写！")
        if time.time() > auth_codes[code]:
            del auth_codes[code]
            raise HTTPException(status_code=403, detail="该授权码已过期，请重新向超管索要！")
   
    # -----------------------------------
    
    record.calculated_score = payload.calculated_score
    record.status = payload.status

    import copy
    new_data = copy.deepcopy(record.student_data) if record.student_data else {}
    if payload.audited_by:
        new_data["audited_by"] = payload.audited_by
    if payload.reject_reason:
        new_data["reject_reason"] = payload.reject_reason
    new_data["audit_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    record.student_data = new_data
    record.student_data = new_data
    from sqlalchemy.orm.attributes import flag_modified
    flag_modified(record, "student_data")
    
    db.commit()
    return {"msg": "操作成功"}
# 2. 新增：超级管理员专属的审核工作量大榜接口
@app.get("/admin_leaderboard")
def get_admin_leaderboard(db: Session = Depends(get_db)):
    records = db.query(models.Record).filter(models.Record.status != 'pending').all()
    counts = {}
    for r in records:
        if r.student_data and isinstance(r.student_data, dict):
            auditor = r.student_data.get("audited_by")
            if auditor:
                counts[auditor] = counts.get(auditor, 0) + 1
                
    result = []
    for username, count in counts.items():
        user = db.query(models.User).filter(models.User.username == username).first()
        name = user.real_name if user else username
        result.append({"username": username, "real_name": name, "audit_count": count})
        
    result.sort(key=lambda x: x["audit_count"], reverse=True)
    return result

@app.get("/leaderboard")
def get_leaderboard(db: Session = Depends(get_db)):
    users = db.query(models.User).filter(models.User.is_admin == False).all()
    board = []
    for u in users:
        total = db.query(func.sum(models.Record.calculated_score)).filter(models.Record.user_id == u.username, models.Record.status == "approved").scalar() or 0.0
        board.append({"username": u.username, "real_name": u.real_name, "total_score": round(total, 2)})
    return sorted(board, key=lambda x: x["total_score"], reverse=True)
# 自动创建真实的物理文件夹
os.makedirs("uploads", exist_ok=True)

# 真实的物理文件上传接口
import time
import uuid
# 【本次新增】：管理员无损修改现有的评价细则模块
@app.put("/items/{item_id}", response_model=schemas.EvaluationItemResponse)
def update_evaluation_item(item_id: int, item: schemas.EvaluationItemCreate, db: Session = Depends(get_db)):
    db_item = db.query(models.EvaluationItem).filter(models.EvaluationItem.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="该细则项目不存在")
    
    # 用新传来的数据覆盖旧数据
    db_item.category = item.category
    db_item.name = item.name
    db_item.input_type = item.input_type
    db_item.config = item.config
    
    db.commit()
    db.refresh(db_item)
    return db_item
@app.post("/upload")
def upload_file(file: UploadFile = File(...)):
    # 1. 获取文件的后缀名 (例如 .pdf 或 .png)
    file_extension = os.path.splitext(file.filename)[1]
    
    # 2. 生成一个绝对不会重复的唯一文件名 (用 UUID 加密字符串 + 当前时间戳)
    unique_filename = f"{uuid.uuid4().hex}_{int(time.time())}{file_extension}"
    
    file_location = f"uploads/{unique_filename}"
    
    with open(file_location, "wb+") as file_object:
        shutil.copyfileobj(file.file, file_object)
        
    # 返回带有唯一文件名的路径
    return {"url": file_location}
# 将所有未匹配到的 GET 请求直接丢给 Vue，完美支持前端路由刷新
# 1. 挂载打包生成的 js、css 等静态资源文件
app.mount("/assets", StaticFiles(directory="dist/assets"), name="assets")

# 【本次新增】挂载真实的佐证材料文件夹，供管理员下载
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# 2. 捕获所有未能匹配到底层 API 的 GET 请求 (这行 catchall 必须在最后面！)
@app.get("/{catchall:path}")
def serve_vue_app(catchall: str):
    return FileResponse("dist/index.html")