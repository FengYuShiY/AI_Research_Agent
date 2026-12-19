# 🤖 多智能体投研报告生成系统 (Multi-Agent AI Research)

基于大模型与 LangGraph 构建的自动化行业研报生成系统。输入行业标的，系统自动调用多智能体（研究员、撰稿人、审核员）进行实时联网检索、长文本撰写与质量审核，并通过 SSE 实时推送工作流进度。

## ✨ 核心特性
- **多智能体协作**：基于 LangGraph 编排 `Researcher` (搜集)、`Writer` (撰写)、`Reviewer` (审核) 三个核心节点，支持“打回重写”的反思机制。
- **真实联网检索**：集成博查 (Bocha) Web Search API，打破大模型知识截止日期限制，获取最新行业资讯。
- **SSE 流式反馈**：通过 Server-Sent Events 实时向前端推送 Agent 当前执行节点，告别漫长等待的黑盒体验。
- **一键容器化部署**：使用 Docker Compose 进行前后端分离的微服务编排，包含 Nginx 反向代理解决跨域问题。

## 🛠️ 技术栈
- **后端**: Python 3.11, FastAPI, LangGraph, LangChain
- **前端**: HTML, TailwindCSS, Marked.js (Markdown渲染)
- **部署**: Docker, Docker Compose, Nginx
- **模型与数据**: DeepSeek-Chat (大语言模型), Bocha AI (搜索引擎)

## 🚀 本地快速启动

1. 克隆仓库:
   ```bash
   git clone https://github.com/FengYuShiY/AI_Research_Agent.git
   cd AI_Research_Agent