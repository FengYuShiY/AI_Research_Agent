from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    # 用于前端聊天界面的消息记录
    messages: Annotated[list, add_messages]
    # 用户的研究任务（比如：帮我分析一下特斯拉）
    task: str
    # 搜索到的资料
    research_data: str
    # 撰写中的报告草稿
    draft_report: str
    # 审核员的意见
    review_feedback: str
    # 修改次数限制，防止死循环
    revision_number: int