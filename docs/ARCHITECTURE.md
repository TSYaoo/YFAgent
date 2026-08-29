# YFAgent 架构

Router 负责选择业务 Agent；Research/Markdown 可并行调用 SubAgent；工具结果写入 MemoryStore；第 13、25、37…轮由 SummaryAgent 汇总完整历史；EmbeddingAgent 为记忆生成向量。
