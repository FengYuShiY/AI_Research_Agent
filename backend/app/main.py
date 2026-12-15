import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage

from app.graph import graph

app = FastAPI(title="多智能体投研报告系统")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default_user"


@app.post("/chat")
async def chat(request: ChatRequest):
    # 定义流式生成器
    async def event_generator():
        try:
            config = {"configurable": {"thread_id": request.thread_id}}
            initial_state = {
                "messages": [HumanMessage(content=request.message)],
                "task": request.message,
                "revision_number": 0
            }

            # 核心：使用 astream 获取每个节点的运行状态
            final_report = ""
            async for event in graph.astream(initial_state, config=config, stream_mode="updates"):
                for node_name, state in event.items():
                    # 根据节点名称推送进度提示
                    if node_name == "researcher":
                        yield f"data: {json.dumps({'type': 'status', 'content': '🔍 研究员正在全网搜集数据...'}, ensure_ascii=False)}\n\n"
                    elif node_name == "writer":
                        yield f"data: {json.dumps({'type': 'status', 'content': '✍️ 撰稿人正在撰写/修改报告...'}, ensure_ascii=False)}\n\n"
                        # 每次撰稿人更新，都记录最新的报告草稿
                        if "draft_report" in state:
                            final_report = state["draft_report"]
                    elif node_name == "reviewer":
                        if state.get("review_feedback") == "APPROVED":
                            yield f"data: {json.dumps({'type': 'status', 'content': '✅ 审核通过！'}, ensure_ascii=False)}\n\n"
                        else:
                            yield f"data: {json.dumps({'type': 'status', 'content': '⚠️ 发现逻辑漏洞，打回重写...'}, ensure_ascii=False)}\n\n"

            # 循环结束，推送最终报告
            yield f"data: {json.dumps({'type': 'report', 'content': final_report}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)}, ensure_ascii=False)}\n\n"

    # 返回 SSE 流式响应
    return StreamingResponse(event_generator(), media_type="text/event-stream")