# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目环境

- 默认环境：`conda activate py312_content_agent`
- 平台：Windows，shell 使用 Bash
- 不要创建虚拟环境（已有 conda 环境）

## 运行命令

```bash
# 直接运行（使用默认任务：写一篇 agent 发展历程的博客）
python content_writer.py

# 指定任务
python content_writer.py "写一篇关于 AI agent 在软件开发中应用的博客"
```

## 第三方依赖

项目依赖没有 `requirements.txt`，核心依赖包括：
- `langchain` — chat model 初始化与消息类型
- `langchain.chat_models.init_chat_model` — 统一的 chat model 创建
- `deepagents` — Deep Agents 框架（`create_deep_agent`, `FilesystemBackend`）
- `pyyaml` — subagent 配置解析
- `python-dotenv` — 从 `.env` 加载 API key
- `tavily` — web search tool（optional，需 TAVILY_API_KEY）

新增第三方包时更新 `requirements.txt`（若不存在则新建）。

## 所需 API Key

在 `.env` 中配置：

| 变量 | 用途 | 必需 |
|------|------|------|
| `DASHSCOPE_API_KEY` | Qwen chat model + Qwen 图像生成 | 是 |
| `TAVILY_API_KEY` | web_search tool | 否（无则搜索返回 error） |

## 架构概览

`content_writer.py` 是基于 **Deep Agents** 框架构建的内容创作 agent。

### 核心流程

```
content_writer.py
  └─ create_content_writer()
       ├─ model: Qwen (via DashScope OpenAI-compatible API)
       ├─ memory: ["/AGENTS.md"]        → agent 系统提示
       ├─ skills: ["/skills/"]          → blog-post, social-media
       ├─ tools: [generate_cover, generate_social_image]
       ├─ subagents: load_subagents()   → 从 subagents.yaml 加载
       └─ backend: FilesystemBackend    → 虚拟文件系统，root 为项目目录
```

### 关键组件

**Model** — `build_chat_model()`：通过 `init_chat_model` 创建 Qwen chat model，使用 DashScope 的 OpenAI 兼容端点。默认模型 `qwen3.5-flash`。

**Tools**：
- `web_search(query, max_results, topic)` — 通过 Tavily API 搜索网络
- `generate_cover(prompt, slug)` — 调用 DashScope Qwen Image API 生成封面图，保存到 `blogs/<slug>/hero.png`
- `generate_social_image(prompt, platform, slug)` — 生成社交平台图片，保存到 `<platform>/<slug>/image.png`

**Subagents** — `load_subagents()` 从 `subagents.yaml` 加载定义，将 YAML 中的工具名（如 `web_search`）映射到实际的 Python tool 对象。当前定义了 `researcher` subagent。

**Skills** — 文件系统中的 Markdown 文件，定义 agent 的具体工作流程：

| Skill | 路径 | 输出 |
|-------|------|------|
| blog-post | `skills/blog-post/SKILL.md` | `blogs/<slug>/post.md` + `hero.png` |
| social-media | `skills/social-media/SKILL.md` | `linkedin/<slug>/post.md` 或 `tweets/<slug>/thread.md` + `image.png` |

**Memory** — `AGENTS.md` 作为 agent 系统提示，定义品牌声音、写作标准、内容支柱。

### 输出目录结构

```
blogs/<slug>/           — 博客文章 + 封面图
linkedin/<slug>/        — LinkedIn 帖子 + 配图
tweets/<slug>/          — Twitter/X 线程 + 配图
```

## 文档维护约定

- `README.md` — 项目主要特性与文件结构变更
- `changelog.md` — 新特性、重要优化记录，每条记录头部注明时间和简要概括
- 若根目录不存在 `changelog.md`，则新建

## MCP 配置

已配置以下 MCP server：

- **LangChain docs MCP** — 查询 LangChain/LangGraph/LangSmith 官方文档
- **Context7 MCP** — 查询通用第三方库文档
- **chrome-devtools MCP** — 浏览器调试与前端问题排查

MCP 使用规则见 `.claude/CLAUDE.md` 的 MCP Usage Rules 部分。
