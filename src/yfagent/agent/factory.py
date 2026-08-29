from .embedding_agent import EmbeddingAgent
from .summary_agent import SummaryAgent
from ..config import load_config
from ..config.models import create_model
from ..tools.registry import get_tools
from .prompts import PromptContext, build_system_prompt

def _create(root, name):
    config = load_config(root)
    return create_model(config, name), get_tools(name, root), build_system_prompt(PromptContext(name)), config

def create_chat_agent(root): return _create(root, "chat")
def create_research_agent(root): return _create(root, "research")
def create_markdown_agent(root): return _create(root, "markdown")
def create_review_agent(root): return _create(root, "review")
def create_summary_agent(root):
    config=load_config(root); return SummaryAgent(config), config
def create_embedding_agent(root): return EmbeddingAgent(load_config(root))
