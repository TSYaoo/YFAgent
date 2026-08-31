from ..agent.prompts import SUBAGENT_PROMPT
from ..config import load_config
from ..tools.registry import ToolRegistry, get_registry


def create_subagent(root, registry: ToolRegistry | None = None):
    config = load_config(root)
    registry = registry or get_registry(root)
    return config, SUBAGENT_PROMPT, registry.get_tools("subagent")