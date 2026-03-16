"""
FastAPI 后端 API
把 Agent 和爬虫功能暴露给前端
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 导入爬虫
from crawler import get_hot_notes, generate_html

# 创建 FastAPI 应用
app = FastAPI(title="小红书热点 API", version="1.0.0")

# 允许跨域（让 React 前端能访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发时允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ 数据模型 ============

class SearchRequest(BaseModel):
    """搜索请求"""
    keyword: str
    min_likes: int = 1000
    scroll_times: int = 5


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str


# ============ API 接口 ============

@app.get("/")
def root():
    """首页"""
    return {
        "message": "小红书热点 API",
        "endpoints": {
            "/search": "搜索热门笔记",
            "/chat": "和 AI Agent 对话（需要配置 API Key）",
        }
    }


@app.post("/search")
def search_notes(request: SearchRequest):
    """
    搜索小红书热门笔记

    - keyword: 搜索关键词
    - min_likes: 最低点赞数
    - scroll_times: 翻页次数
    """
    try:
        print(f"🔍 收到搜索请求: {request.keyword}")
        notes = get_hot_notes(
            keyword=request.keyword,
            min_likes=request.min_likes,
            scroll_times=request.scroll_times
        )

        return {
            "success": True,
            "keyword": request.keyword,
            "min_likes": request.min_likes,
            "count": len(notes),
            "notes": notes
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat")
def chat_with_agent(request: ChatRequest):
    """
    和 AI Agent 对话
    Agent 会理解你的意图，自动调用爬虫
    """
    # 检查 API Key
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="未配置 API Key，请先在 .env 文件中设置 ANTHROPIC_API_KEY"
        )

    try:
        # 延迟导入，避免没有 API Key 时报错
        from agent import create_xhs_agent, chat_with_agent as agent_chat

        agent = create_xhs_agent()
        response = agent_chat(agent, request.message)

        return {
            "success": True,
            "message": request.message,
            "response": response
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health_check():
    """健康检查"""
    return {"status": "ok"}


# ============ 启动服务 ============

if __name__ == "__main__":
    import uvicorn
    print("=" * 50)
    print("🚀 启动小红书热点 API 服务")
    print("=" * 50)
    print("\n访问 http://localhost:8000 查看 API")
    print("访问 http://localhost:8000/docs 查看 API 文档\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)
