import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .llm_client import is_live
from .screener import screen_resumes

app = FastAPI(title="简历批量筛选助手")

class Resume(BaseModel):
    name: str
    text: str

class ScreenRequest(BaseModel):
    jd: str
    resumes: list[Resume]

@app.get("/api/info")
def info():
    """项目信息接口——面试官打开API第一眼就能看到这是什么。"""
    return {
        "name": "简历批量筛选助手",
        "name_en": "Resume Batch Screener",
        "version": "1.0.0",
        "description": "上传JD+多份简历，并发打分，按匹配度排序",
        "description_en": "Upload JD + resumes, parallel scoring, sorted by match score",
        "architecture": "parallel scoring (asyncio.gather), JD-anchored evaluation",
        "github": "https://github.com/henghenghuang288/resume-screener",
        "endpoints": [
                "/api/health",
                "/api/screen"
        ]
}


@app.get("/api/health")
def health():
    return {"status": "ok", "live_mode": is_live()}

@app.post("/api/screen")
async def screen(body: ScreenRequest):
    if not body.jd.strip():
        raise HTTPException(status_code=400, detail="请填写岗位 JD")
    if not body.resumes:
        raise HTTPException(status_code=400, detail="请至少添加一份简历")
    if len(body.resumes) > 20:
        raise HTTPException(status_code=400, detail="演示版最多同时筛选 20 份简历")
    return await screen_resumes(body.jd, [{"name": r.name, "text": r.text} for r in body.resumes])

_FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
app.mount("/", StaticFiles(directory=_FRONTEND_DIR, html=True), name="frontend")
