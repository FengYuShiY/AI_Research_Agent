import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langgraph.graph import StateGraph, END

from app.state import AgentState
from app.tools import web_search

load_dotenv()

# 初始化大模型
model = ChatOpenAI(
    model="deepseek-chat",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
    temperature=0.7
)


# ================= 1. 定义节点（各个打工人） =================

def researcher_node(state: AgentState):
    """研究员：负责调用博查搜索"""
    print("--- [研究员] 正在搜索资料 ---")
    query = state["task"]

    # 调用搜索工具
    search_results = web_search.invoke(query)

    return {"research_data": search_results}


def writer_node(state: AgentState):
    """撰稿人：根据资料写报告"""
    print("--- [撰稿人] 正在撰写报告 ---")
    task = state["task"]
    research_data = state["research_data"]
    feedback = state.get("review_feedback", "")

    # 如果是被打回重写，要把审核意见带上
    revision_prompt = ""
    if feedback:
        revision_prompt = f"\n上一版报告被打回，审核意见如下，请务必修改：\n{feedback}"

    prompt = f"""你是一名资深的行业分析师。
请根据以下搜索到的资料，撰写一份关于【{task}】的专业分析报告。
{revision_prompt}

资料如下：
{research_data}

要求：结构清晰，分点论述，数据准确。直接输出报告内容。"""

    response = model.invoke([HumanMessage(content=prompt)])

    # 更新修改次数
    revision_number = state.get("revision_number", 0) + 1

    return {"draft_report": response.content, "revision_number": revision_number}


def reviewer_node(state: AgentState):
    """审核员：审查报告，给意见或通过"""
    print("--- [审核员] 正在审核报告 ---")
    draft_report = state["draft_report"]

    prompt = f"""你是一名严格的报告审核主编。
请审查以下报告草稿，检查是否有逻辑漏洞、事实错误或内容不完整。

报告草稿：
{draft_report}

如果报告质量达标，请直接回复 "APPROVED"（只回复这个词）。
如果报告需要修改，请详细列出修改意见（不要加任何前缀，直接写意见）。"""

    response = model.invoke([HumanMessage(content=prompt)])
    feedback = response.content.strip()

    return {"review_feedback": feedback}


# ================= 2. 定义路由（主管的决策） =================

def review_router(state: AgentState):
    """决定是继续修改还是结束"""
    feedback = state.get("review_feedback", "")
    revision_number = state.get("revision_number", 0)

    # 如果审核通过，或者已经修改了 3 次，就强制结束
    if feedback == "APPROVED" or revision_number >= 3:
        print("--- [主编] 报告审核通过，任务完成！ ---")
        return "end"
    else:
        print("--- [主编] 报告质量不达标，打回重写！ ---")
        return "rewrite"


# ================= 3. 构建图（组装流水线） =================

builder = StateGraph(AgentState)

# 添加节点
builder.add_node("researcher", researcher_node)
builder.add_node("writer", writer_node)
builder.add_node("reviewer", reviewer_node)

# 设置入口点
builder.set_entry_point("researcher")

# 添加固定边
builder.add_edge("researcher", "writer")
builder.add_edge("writer", "reviewer")

# 添加条件边（根据审核结果决定走向）
builder.add_conditional_edges(
    "reviewer",
    review_router,
    {
        "end": END,
        "rewrite": "writer"  # 如果打回，就回到 writer 节点重写
    }
)

# 编译图
graph = builder.compile()