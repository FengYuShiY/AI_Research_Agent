import os
import requests
from langchain_core.tools import tool


@tool
def web_search(query: str, count: int = 5) -> str:
    """使用博查 Web Search API 进行联网搜索，获取实时网页信息。
    参数:
    - query: 搜索关键词
    - count: 返回的搜索结果数量，默认 5
    """
    api_key = os.getenv("BOCHA_API_KEY")
    if not api_key:
        return "错误：未配置 BOCHA_API_KEY 环境变量。"

    url = "https://api.bochaai.com/v1/web-search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "query": query,
        "freshness": "noLimit",
        "summary": True,
        "count": count
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()

        if data.get("code") != 200 or not data.get("data"):
            return f"搜索失败：{data.get('msg', '未知错误')}"

        webpages = data["data"]["webPages"]["value"]
        if not webpages:
            return "未找到相关结果。"

        formatted = []
        for i, page in enumerate(webpages, 1):
            formatted.append(
                f"[{i}] 标题：{page.get('name', '无标题')}\n"
                f"    链接：{page.get('url', '')}\n"
                f"    摘要：{page.get('summary', page.get('snippet', ''))}\n"
            )
        return "\n".join(formatted)

    except Exception as e:
        return f"搜索请求异常：{str(e)}"