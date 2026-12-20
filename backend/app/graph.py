import os
import asyncio
from typing import Literal
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END

from app.state import AgentState
from app.tools import web_search

load_dotenv()

model = ChatOpenAI(
    model="deepseek-chat",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
    temperature=0.7
)


async def researcher_node(state: AgentState):
    print("--- [研究员] 正在搜索资料 ---")
    query = state["task"]
    search_results = await asyncio.to_thread(web_search.invoke, query)
    return {"research_data": search_results}


async def writer_node(state: AgentState):
    print("--- [撰稿人] 正在撰写报告 ---")
    task = state["task"]
    research_data = state.get("research_data", "")
    feedback = state.get("review_feedback", "")

    revision_prompt = ""
    if feedback and "APPROVED" not in feedback.upper():
        revision_prompt = f"\n上一版报告被打回，审核意见如下，请务必修改：\n{feedback}"

    prompt = f"""你是一名资深的行业分析师。
请根据以下搜索到的资料，撰写一份关于【{task}】的专业分析报告。
{revision_prompt}

资料如下：
{research_data}

要求：结构清晰，分点论述，数据准确。直接输出报告内容。"""

    response = await model.ainvoke([HumanMessage(content=prompt)])
    revision_number = state.get("revision_number", 0) + 1
    return {
        "draft_report": response.content,
        "revision_number": revision_number
    }


async def reviewer_node(state: AgentState):
    print("--- [审核员] 正在审核报告 ---")
    draft_report = state.get("draft_report", "")

    prompt = f"""你是一名严格的报告审核主编。
请审查以下报告草稿，检查是否有逻辑漏洞、事实错误或内容不完整。

报告草稿：
{draft_report}

如果报告质量达标，请直接回复 "APPROVED"（只回复这个词）。
如果报告需要修改，请详细列出修改意见（不要加任何前缀，直接写意见）。"""

    response = await model.ainvoke([HumanMessage(content=prompt)])
    feedback = response.content.strip()
    return {"review_feedback": feedback}


def review_router(state: AgentState) -> Literal["end", "rewrite"]:
    feedback = state.get("review_feedback", "")
    revision_number = state.get("revision_number", 0)

    if "APPROVED" in feedback.upper() or revision_number >= 2:
        print("--- [主编] 报告审核通过，任务完成！ ---")
        return "end"
    else:
        print("--- [主编] 报告质量不达标，打回重写！ ---")
        return "rewrite"


builder = StateGraph(AgentState)

builder.add_node("researcher", researcher_node)
builder.add_node("writer", writer_node)
builder.add_node("reviewer", reviewer_node)

builder.set_entry_point("researcher")
builder.add_edge("researcher", "writer")
builder.add_edge("writer", "reviewer")

builder.add_conditional_edges(
    "reviewer",
    review_router,
    {
        "end": END,
        "rewrite": "writer"
    }
)

graph = builder.compile()