# Content Builder Agent

基于 Deep Agents 框架构建的内容创作 agent，支持博客文章和社交媒体内容的自动生成。

## 环境

```bash
conda activate py312_content_agent
```

## 快速开始

1. 在 `.env` 中配置 API key：
   - `DASHSCOPE_API_KEY`（必需）— Qwen chat model + 图像生成
   - `TAVILY_API_KEY`（可选）— web search tool

2. 运行：
   ```bash
   python content_writer.py "写一篇关于 AI agent 的博客"
   ```

## 主要特性

- **博客文章生成** — 自动研究话题 → 撰写文章 → 生成封面图
- **社交媒体内容** — LinkedIn 帖子 / Twitter 线程 + 配图
- **Subagent 机制** — `researcher` subagent 负责研究，主 agent 负责写作
- **Skills 驱动** — `blog-post` 和 `social-media` skill 定义完整工作流程
- **Qwen 集成** — 通过 DashScope 使用 Qwen chat + 图像模型

## 项目文件结构

```
content_writer.py          # 主入口，Deep Agents 装配
subagents.yaml             # Subagent 定义（researcher）
AGENTS.md                  # Agent 系统提示（品牌声音、写作标准）
skills/                    # Skill 定义
  blog-post/SKILL.md       #   博客写作流程
  social-media/SKILL.md    #   社交媒体写作流程
blogs/                     # 生成的博客输出
linkedin/                  # 生成的 LinkedIn 输出
tweets/                    # 生成的 Twitter 输出
```
