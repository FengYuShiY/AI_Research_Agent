import asyncio
import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from datetime import timedelta

from app.graph import graph
from app.database import init_db, SessionLocal, Report

app = FastAPI(title="多智能体投研报告系统")
init_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default_user"


background_tasks = set()


@app.post("/chat")
async def chat(request: ChatRequest):
    async def event_generator():
        queue = asyncio.Queue()

        async def run_task():
            final_report = ""
            try:
                config = {"configurable": {"thread_id": request.thread_id}}
                initial_state = {
                    "messages": [HumanMessage(content=request.message)],
                    "task": request.message,
                    "revision_number": 0
                }

                async for event in graph.astream(
                    initial_state,
                    config=config,
                    stream_mode="updates"
                ):
                    for node_name, state in event.items():
                        if node_name == "researcher":
                            await queue.put({
                                "type": "status",
                                "content": "🔍 研究员正在全网搜集数据..."
                            })
                        elif node_name == "writer":
                            await queue.put({
                                "type": "status",
                                "content": "✍️ 撰稿人正在撰写/修改报告..."
                            })
                            if state and "draft_report" in state:
                                final_report = state["draft_report"]
                        elif node_name == "reviewer":
                            if state and state.get("review_feedback") == "APPROVED":
                                await queue.put({
                                    "type": "status",
                                    "content": "✅ 审核通过！"
                                })
                            else:
                                await queue.put({
                                    "type": "status",
                                    "content": "⚠️ 发现逻辑漏洞，打回重写..."
                                })

                if final_report:
                    def save_report():
                        db = SessionLocal()
                        try:
                            new_report = Report(
                                thread_id=request.thread_id,
                                task=request.message,
                                content=final_report
                            )
                            db.add(new_report)
                            db.commit()
                            db.refresh(new_report)
                            return new_report.id
                        finally:
                            db.close()

                    report_id = await asyncio.to_thread(save_report)
                    print(f"💾 报告已保存到数据库，ID: {report_id}")

                    await queue.put({
                        "type": "report",
                        "content": final_report,
                        "report_id": report_id
                    })

            except Exception as e:
                print(f"❌ 生成任务异常: {e}")
                await queue.put({"type": "error", "content": str(e)})
            finally:
                await queue.put(None)

        task = asyncio.create_task(run_task())
        background_tasks.add(task)
        task.add_done_callback(background_tasks.discard)

        try:
            while True:
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue

                if item is None:
                    break

                yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"

            yield "data: [DONE]\n\n"
        except asyncio.CancelledError:
            raise

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/reports", summary="获取历史报告列表")
def get_reports():
    db = SessionLocal()
    try:
        reports = db.query(Report).order_by(Report.created_at.desc()).limit(20).all()
        return [
            {
                "id": r.id,
                "task": r.task,
                "created_at": (r.created_at + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M"),
                "content": r.content
            }
            for r in reports
        ]
    finally:
        db.close()