from ..config import load_config
from ..config.models import create_model
from ..tools.registry import get_tools
from ..agent.prompts import SUBAGENT_PROMPT
def create_subagent(root):
    config=load_config(root)
    return config, SUBAGENT_PROMPT, get_tools("subagent", root)
