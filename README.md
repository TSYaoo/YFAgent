# YFAgent

YFAgent 是一个基于 LangGraph 和 LangChain 的通用多 Agent 研究助手。它先判断用户意图，再选择聊天、研究、Markdown 生成或审核流程；需要外部资料时可以调用网页搜索、视觉模型、项目文件工具以及 MCP 外部程序。

当前版本适合学习多 Agent 架构、构建个人研究助手和继续二次开发。它已经具备完整主链路和自动测试，但仍需要结合具体业务补充认证、服务化部署和更严格的数据权限控制，才能用于生产环境。

## 核心能力

- Router Agent 自动判断任务类型，不会每轮都生成文件。
- Chat、Research、Markdown、Review Agent 可以分别配置模型。
- Planner 将研究任务拆分为 2～4 个问题，由 SubAgent 线程池并行执行。
- Agent 使用 ReAct 风格的“模型→工具→模型”循环。
- Markdown 使用“并行研究→草稿→审核→修订→校验”闭环。
- MCP 可以把外部 Python、Node.js、Java 等程序动态注册为工具。
- 图片工具将本地图片编码为多模态消息，交给 Vision 模型分析。
- MemoryStore 保存任务记忆和长期记忆，使用 BM25 与向量排序融合检索。
- 第 13、25、37……轮自动调用 Summary Agent 压缩历史。
- 会话、路由、研究结果、模型状态、工具调用和生成文件均可持久化。
- 当前为简易可用的prompt，可根据需求修改。

## 系统架构

```text
用户输入
  ↓
TaskRunner
  ↓
LangGraph
  ├── route ──→ Chat Agent ──────────────┐
  ├── route ──→ Research Agent           │
  │                 ↓                    │
  │              Planner                 │
  │                 ↓                    │
  │       SubAgent 1 / 2 / 3 并行        │
  ├── route ──→ Markdown Agent           │
  │                 ↓                    │
  │        研究 → 草稿 → Review → 修订   │
  └── route ──→ Review Agent             │
                                         ↓
                                      TaskResult
                                         ↓
              conversation / memory / log / report
```

主流程位于：

- `src/yfagent/tasks/runner.py`：会话和业务流程控制。
- `src/yfagent/agent/graph.py`：真正参与执行的 LangGraph 状态图。
- `src/yfagent/agent/router.py`：模型路由和关键词保底路由。
- `src/yfagent/agent/factory.py`：按 Agent 名称装配模型、工具和 Prompt。

## Agent 分工

| Agent | 职责 | 默认输出 |
|---|---|---|
| Router | 识别意图，选择业务 Agent | JSON 路由结果 |
| Chat | 普通问答、解释和连续追问 | 控制台文本 |
| Research | 规划问题、并行调查、综合证据 | 研究回答 |
| Markdown | 研究、生成草稿、审核、修订和保存 | `report.md` |
| Review | 检查事实、引用、逻辑和代码 | 审核意见 |
| Summary | 压缩完整会话历史 | `session_summary.md` |
| Embedding | 为记忆和查询生成向量 | 向量数组 |
| Vision | 分析本地图片 | 图片分析文本 |
| SubAgent | 完成一个独立研究问题 | 结构化调查结果 |

## 安装

要求 Python 3.11 或更高版本。

```powershell
cd D:\YFAgent
python -m pip install -e .
```

安装开发和测试依赖：

```powershell
python -m pip install -e ".[dev]"
```

## 厂商无关的模型配置

YFAgent 不绑定任何模型厂商。`models.<name>.use` 使用 `Python模块:类名` 指定任意 LangChain 聊天模型或 Embedding 实现，代码通过 `importlib` 动态加载。

通用配置结构：

```yaml
models:
  default:
    use: 你安装的Python模块:聊天模型类
    model: 模型服务中的模型名称
    api_key: 模型服务密钥
    base_url: 模型服务地址
    requires_api_key: true
    fields:
      model: model
      api_key: api_key
      base_url: base_url
      max_tokens: max_tokens
    params: {}

  router:
    extends: default
    temperature: 0.0
    max_tokens: 2048
```

字段含义：

| 字段 | 作用 |
|---|---|
| `use` | LangChain 实现的模块路径和类名 |
| `extends` | 继承另一个模型配置，只覆盖不同参数 |
| `model` | 服务端模型 ID |
| `api_key` | 可直接填写，也可写 `$环境变量名` |
| `base_url` | 可选的模型服务根地址 |
| `requires_api_key` | 本地模型可设置为 `false` |
| `fields` | 将通用字段映射为具体类的构造参数名 |
| `params` | 原样传给模型类的其他构造参数 |

不同 Agent 只引用逻辑配置名：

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
    vision: vision
    embedding: embedding
```

下面是可选示例，不是项目默认绑定。

DeepSeek 或其他 OpenAI 兼容接口：

```yaml
use: langchain_openai:ChatOpenAI
model: deepseek-chat
api_key: $MODEL_API_KEY
base_url: https://你的服务地址/v1
```

Claude：

```yaml
use: langchain_anthropic:ChatAnthropic
model: 你的Claude模型名称
api_key: $MODEL_API_KEY
fields:
  api_key: api_key
  max_tokens: max_tokens
```

Gemini：

```yaml
use: langchain_google_genai:ChatGoogleGenerativeAI
model: 你的Gemini模型名称
api_key: $MODEL_API_KEY
fields:
  api_key: google_api_key
  max_tokens: max_output_tokens
```

本地 Ollama：

```yaml
use: langchain_ollama:ChatOllama
model: 你的本地模型名称
base_url: http://localhost:****
requires_api_key: false
```

Embedding 同样使用 `use` 动态指定实现，只要求该类提供 `embed_query()` 方法。安装对应可选依赖：

```powershell
python -m pip install -e ".[openai-compatible]"
python -m pip install -e ".[anthropic]"
python -m pip install -e ".[google]"
python -m pip install -e ".[ollama]"
```

只安装实际使用的集成即可，不需要全部安装。

## 启动

在 PowerShell 中：

```powershell
cd D:\YFAgent
python app.py
```

在 PyCharm 中可以直接打开 `app.py`，点击 Run。输入 `exit` 会关闭会话并释放 MCP 外部进程。

如果存在历史会话，程序会提示输入 `session_id`；直接回车会创建新会话。

## Router 如何工作

Router 接收：

```text
会话摘要 + 最近12轮原始对话 + 当前用户请求
```

模型应该返回：

```json
{"agent":"research","output_mode":"text","reason":"需要查询外部资料"}
```

如果模型不可用、返回内容不是 JSON 或 Agent 名称非法，系统会使用关键词保底路由。

## Research 与 SubAgent 并行

Research Agent 先调用 Planner，要求模型只返回 JSON 数组：

```json
["研究市场背景", "收集主要产品", "比较核心能力", "总结风险"]
```

这些问题通过 `ThreadPoolExecutor` 并行执行。每个 SubAgent 拥有独立消息列表和禁用工具集合，但共享一个会话级 ToolRegistry，因此不会反复启动 MCP 外部程序。

单个工具失败只会停用该工具，其他工具和其他 SubAgent 仍然继续。

## Markdown 可靠生成闭环

只有用户明确要求文档时才进入 Markdown 流程：

```text
Planner 拆分资料需求
  ↓
SubAgent 并行收集证据
  ↓
Markdown Agent 生成 report_draft.md
  ↓
Review Agent 生成 report_review.md
  ↓
Markdown Agent 根据审核意见修订
  ↓
Markdown Validator 生成 report_validation.json
  ↓
通过审核和校验？
  ├─ 否：回到 Markdown Agent，继续使用搜索、文件或 MCP 工具补证据并修订
  └─ 是：保存 report.md
```

Markdown 生成阶段是一个有界反馈循环：每一轮都允许 Markdown Agent 和 Review Agent
调用可用工具（包括 MCP 工具），只有 Markdown 校验通过且 Review Agent 明确返回
“审核结论：通过”才会交付 `report.md`。循环硬上限为 100 轮；达到上限仍未通过时
任务以 `MARKDOWN_LOOP_LIMIT` 错误结束，并保留最后一轮草稿、审核意见和校验结果供诊断。

循环轮数可在 `conf.yaml` 中修改：

```yaml
agent:
  markdown_loop_limit: 100
```

该值会被限制在 1～100 之间，修改后重启 YFAgent 生效。

所有文件位于当前会话目录，不会覆盖其他会话。

## 工具系统

内置工具位于 `src/yfagent/tools/`：

| 工具 | 作用 |
|---|---|
| `web_search` | 搜索公开网页 |
| `read_text_file` | 读取项目目录内的 UTF-8 文件 |
| `create_todo` | 生成任务清单 |
| `write_markdown` | 在项目目录内写入 `.md` 文件 |
| `inspect_image` | 使用 Vision 模型分析项目目录内图片 |
| MCP tools | 动态调用外部程序 |

文件工具会拒绝访问项目目录之外的路径。图片默认限制为 20MB。

## MCP 外部程序

当前 MCP 模块实现的是轻量 JSON Lines stdio 工具桥接，支持 `tools/list` 和 `tools/call`。它不是官方 MCP SDK 的完整 `initialize/resources/prompts` 实现。

配置示例：

```yaml
mcp:
  enabled: true
  servers:
    - name: sqlite
      command: python
      args: [examples/sqlite_mcp_server.py]
      env:
        SQLITE_DB: D:/data/app.db
      timeout_seconds: 30
```

工具发现请求：

```json
{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}
```

工具调用请求：

```json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"query","arguments":{"sql":"SELECT 1"}}}
```

MCPManager 在一个会话中只启动一次外部程序，并缓存工具定义。MCPClient 使用请求锁、递增请求 ID、响应队列和超时控制；程序退出时会关闭外部进程。

数据库连接代码写在外部程序中。建议数据库账号只授予只读权限，并限制查询时间、返回行数和敏感字段。

## Memory 与上下文

研究结果会写入：

```text
outputs/<session_id>/memory/working.jsonl
```

重要性达到阈值的内容还会写入：

```text
memory/long_term.jsonl
```

MemoryEntry 使用内容哈希生成 ID，相同记忆不会重复写入。查询时分别计算 BM25 排名和向量相似度排名，再通过 Reciprocal Rank Fusion 合并。

远程 Embedding 不可用时，会自动使用本地特征哈希向量。

## 自动摘要和会话恢复

完整会话始终保存在 `conversation.json`。第 13、25、37……轮生成摘要。Summary 模型失败时使用本地保底摘要，避免上下文无限增长。

后续业务 Agent 的上下文由以下信息组成：

```text
session_summary.md
 最近12轮原始对话
 与当前问题相关的 Memory
 当前请求
```

会话目录结构：

```text
outputs/<session_id>/
├── conversation.json
├── route.json
├── research.json
├── markdown_research.json
├── session_state.json
├── session_summary.md
├── report_draft.md
├── report_review.md
├── report_validation.json
├── report.md
├── state.json
├── memory/
│   ├── working.jsonl
│   └── working.md
└── logs/
    └── session.log
```

## 日志

`logs/session.log` 使用 JSON Lines，记录：

- 当前 Agent 和阶段；
- 每轮模型输入消息数；
- 模型返回内容；
- 工具名称和参数；
- 工具结果预览；
- MCP 启动错误；
- Summary 和 Embedding 阶段。

Markdown 最终正文保存在文件中，避免把整篇文档重复写入日志。

## 项目结构

```text
src/yfagent/
├── agent/          # Graph、Router、Factory、Prompt、State
├── config/         # YAML 加载、模型创建和默认回退
├── errors/         # 统一业务异常
├── mcp/            # 外部程序配置、客户端和生命周期管理
├── memory/         # 记忆、Embedding、BM25 和融合检索
├── subagents/      # 并行执行和独立工具循环
├── tasks/          # TaskRunner、结果对象、进度日志
├── tools/          # 内置工具和工具注册中心
├── validation/     # Markdown、引用和事实校验
├── observability/  # 事件日志
├── skills/         # Skill 文件加载
└── api/            # 调用接口
```

## 自动测试

运行：

```powershell
python -m pytest -q
```

当前测试覆盖：

- Router JSON 解析和关键词回退；
- LangGraph 指定 Agent 路由；
- Memory 去重和融合检索；
- 第 13 轮自动摘要；
- Workspace 路径越界保护；
- MCP 外部程序工具发现和调用；
- 会话持久化。

编译检查：

```powershell
python -m compileall -q src app.py examples tests
```

## GitHub 安全

`.gitignore` 已排除：

```text
.env
.idea/
outputs/
memory/*.jsonl
memory/*.md
__pycache__/
*.pyc
*.db
```

提交前仍建议执行：

```powershell
git status --short
git diff --check
```

## 当前边界

- MCP 是轻量 stdio 工具桥接，不是完整官方 MCP 客户端。
- Memory 使用 JSONL，适合个人项目和中小规模数据；大规模部署应改用 pgvector、Milvus 或其他向量数据库。
- 当前入口是 CLI，尚未包含用户认证、HTTP API、任务队列和分布式部署。
- 工具权限已限制在项目目录，但生产环境仍应使用进程隔离、只读数据库账号和审计策略。
