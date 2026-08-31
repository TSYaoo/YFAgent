from pathlib import Path

from .embedding_agent import EmbeddingAgent
from .prompts import PromptContext, build_system_prompt
from .summary_agent import SummaryAgent
from ..config import load_config
from ..config.models import create_model
from ..tools.registry import ToolRegistry, get_registry


def _create(root: Path, name: str, registry: ToolRegistry | None = None):
    config = load_config(root)
    registry = registry or get_registry(root)
    agent_config = config.get("agent", {})
    prompt = build_system_prompt(PromptContext(
        agent_name=name,
        max_turns=int(agent_config.get("max_tool_turns", 12)),
        subagent_enabled=name in {"research", "markdown"},
        memory_enabled=bool(config.get("memory", {}).get("enabled", True)),
        mcp_enabled=bool(config.get("mcp", {}).get("enabled", False)),
    ))
    return create_model(config, name), registry.get_tools(name), prompt, config


def create_chat_agent(root, registry=None): return _create(root, "chat", registry)
def create_research_agent(root, registry=None): return _create(root, "research", registry)
def create_markdown_agent(root, registry=None): return _create(root, "markdown", registry)
def create_review_agent(root, registry=None): return _create(root, "review", registry)

def create_summary_agent(root):
    config = load_config(root)
    return SummaryAgent(config), config

def create_embedding_agent(root):
    return EmbeddingAgent(load_config(root))