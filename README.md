# YFAgent

YFAgent 是一个支持多轮会话、网页检索、外部 MCP 工具、并行 SubAgent、长期记忆和 Markdown 文档生成的通用智能 Agent。它不会把每次对话都当作文档任务，而是先由 Router Agent 判断用户意图，再选择合适的业务 Agent。

## 能做什么

- 普通问答、解释概念和连续追问（Chat Agent）
- 网页资料检索、多来源研究和事实整理（Research Agent）
- 在明确要求时生成项目文档、研究报告或 Markdown 文件（Markdown Agent）
- 审核已有文档的事实、引用、结构和遗漏（Review Agent）
- 将外部 Python、Node.js、Java 等程序注册为 MCP 工具
- 将研究结果保存为任务记忆，并使用关键词和向量进行检索
- 会话超过 12 轮时自动生成摘要，后续使用“摘要 + 最近 12 轮 + 相关记忆”继续工作
- prompt目前只提供简易版本，需要的可自行编写

## 运行环境

- Python 3.11 或更高版本
- 可访问所配置的大模型接口
- 网页搜索使用 `ddgs`；MCP 外部程序按配置单独安装

## 安装与启动

```powershell
python -m pip install -e .
python app.py
```

首次使用前，编辑 [conf.yaml](conf.yaml)，填写每个模型的 `model`、`api_key` 和 `base_url`。没有可用的专用模型时，系统会回退到 `default` 模型。

## 一次任务的执行流程

```text
用户输入
  ↓
TaskRunner.handle()
  ↓
Router Agent 读取当前请求和会话上下文
  ↓
选择 chat / research / markdown / review
  ↓
业务 Agent 调用内置工具、MCP 工具或 SubAgent
  ↓
记录模型状态、工具调用和结果
  ↓
写入 conversation.json
  ↓
研究结果写入 MemoryStore
  ↓
第 13、25、37…轮调用 SummaryAgent
  ↓
保存 session_summary.md，供下一轮继续使用
```

## Agent 分工

### Router Agent

文件：`src/yfagent/agent/router.py`

Router 只负责分类，不负责完成任务。它读取当前问题和历史上下文，输出 JSON：

```json
{"agent":"research","output_mode":"text","reason":"需要检索外部资料"}
```

如果模型调用失败，会使用关键词进行保底路由。

### Chat Agent

处理普通问答和连续对话。默认返回文本，不创建 `report.md`。

### Research Agent

负责资料调查。它可以调用网页搜索、MCP 工具和并行 SubAgent，最后合并结果并写入任务记忆。

### Markdown Agent

只有 Router 判断用户明确要求文档、报告、教程或 Markdown 文件时才运行。生成内容保存到当前会话目录的 `report.md`。

### Review Agent

审核已有结果，包括事实、引用、逻辑结构、参数说明和遗漏。

### Summary Agent

每累计 12 轮生成一次会话摘要：第 13、25、37…轮触发。摘要保存到：

```text
outputs/<session_id>/session_summary.md
```

### Embedding Agent

为记忆内容和搜索查询生成向量。优先使用配置的远程 embedding 模型，调用失败时自动使用本地特征哈希算法，不会因为 embedding 服务不可用而终止任务。

## SubAgent 并行执行

Research Agent 可以把任务拆成多个独立问题。`SubAgentExecutor` 使用 `ThreadPoolExecutor` 并行执行，每个 SubAgent 都有独立的 Prompt、工具调用循环和结果对象，最终由主 Agent 汇总。

## 内置工具

工具位于 `src/yfagent/tools/`：

| 工具 | 用途 |
|---|---|
| `web_search` | DuckDuckGo 网页搜索 |
| `read_text_file` | 读取文本文件 |
| `create_todo` | 创建任务清单 |
| `write_markdown` | 写入 Markdown |
| `inspect_image` | 准备图片分析 |
| MCP 工具 | 由外部程序动态发现 |

工具执行失败时会记录错误并停用当前工具，继续尝试其他工具。

## MCP 外部程序接入

MCP 外部程序是独立进程，YFAgent 通过 stdin/stdout 传输 JSON Lines。配置示例：

```yaml
mcp:
  enabled: true
  servers:
    - name: sqlite
      command: python
      args:
        - examples/sqlite_mcp_server.py
      env:
        SQLITE_DB: D:/data/app.db
```

外部程序需要响应两个方法：

```json
{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"query","arguments":{"sql":"SELECT 1"}}}
```

`tools/list` 返回工具名、描述和参数结构，YFAgent 将其转换为 LangChain `StructuredTool`，然后注入 Chat、Research、Markdown、Review 和 SubAgent。数据库驱动和数据库凭据由外部程序负责，YFAgent 本身不直接连接数据库。

示例程序位于 [examples/sqlite_mcp_server.py](examples/sqlite_mcp_server.py)。

## Memory 与会话恢复

每次启动会话只创建一个会话目录和一个日志文件：

```text
outputs/<session_id>/
├── conversation.json       # 完整用户与 Agent 对话
├── route.json              # 路由结果
├── research.json           # 研究问题和 SubAgent 结果
├── session_state.json      # 当前轮数和摘要轮次
├── session_summary.md      # SummaryAgent 生成的摘要
├── memory/
│   ├── working.jsonl       # 当前任务的完整记忆和向量
│   └── working.md          # 当前任务的可读摘要
└── logs/session.log        # 模型状态和工具调用日志
```

重要记忆会追加到项目根目录的 `memory/long_term.jsonl`。重新启动时可以输入历史 `session_id` 恢复会话。

下一轮上下文不是只读取上一轮，而是：

```text
session_summary.md
  + conversation.json 最近 12 轮
  + MemoryStore 相关检索结果
  + 当前用户请求
```

## 模型配置

`conf.yaml` 可以为每个 Agent 单独指定模型：

```yaml
agent:
  models:
    router: router
    chat: chat
    research: research
    markdown: markdown
    review: review
    subagent: subagent
    summary: summary
    embedding: embedding
```

每个模型条目支持：

```yaml
model: YOUR_MODEL
api_key: YOUR_API_KEY
base_url: https://api.openai.com/v1
temperature: 0.1
max_tokens: 4096
```

不要把真实密钥提交到 GitHub。运行日志、会话输出、长期记忆、`.env`、`.idea` 和 Python 缓存已经由 `.gitignore` 排除。

## 代码入口

| 文件 | 作用 |
|---|---|
| `app.py` | PyCharm 一键启动入口 |
| `src/yfagent/tasks/runner.py` | 会话主循环和 Agent 调度 |
| `src/yfagent/agent/factory.py` | 创建各类 Agent |
| `src/yfagent/agent/router.py` | 意图路由 |
| `src/yfagent/memory/store.py` | 记忆保存和检索 |
| `src/yfagent/mcp/manager.py` | MCP 工具发现和转换 |
| `src/yfagent/subagents/runner.py` | SubAgent 执行和工具循环 |
| `src/yfagent/tasks/progress.py` | 状态与日志记录 |

## 故障排查

- `模型调用失败`：检查 `conf.yaml` 的 `api_key`、`base_url`、模型名称和网络。
- `没有进行网页搜索`：确认模型返回了工具调用，并检查 `session.log` 中的工具状态。
- `MCP 工具没有出现`：确认 `mcp.enabled: true`、命令可执行、外部程序能返回 `tools/list`。
- `按回车没有反应`：必须在控制台输入任务；空输入会被忽略，输入 `exit` 退出。
- `embedding 服务不可用`：系统会自动切换到本地向量算法。

## 开发检查

```powershell
python -m compileall -q src app.py examples
```
