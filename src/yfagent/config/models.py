import os
from langchain_openai import ChatOpenAI

def _value(value, env_name="OPENAI_API_KEY"):
    if not value:
        return os.getenv(env_name)
    return os.getenv(value, value)

def _item(config, agent):
    mapping = config.get("agent", {}).get("models", {})
    key = mapping.get(agent, "default")
    return config.get("models", {}).get(key) or config.get("models", {}).get("default", {})

def create_model(config: dict, agent: str = "default") -> ChatOpenAI:
    item = _item(config, agent)
    kwargs = {"model": item.get("model", "gpt-4o-mini"), "api_key": _value(item.get("api_key")), "temperature": float(item.get("temperature", 0.1)), "max_tokens": int(item.get("max_tokens", 4096))}
    if item.get("base_url"):
        kwargs["base_url"] = item["base_url"].rstrip("/").removesuffix("/chat/completions").removesuffix("/responses")
    try:
        return ChatOpenAI(**kwargs)
    except Exception:
        if agent != "default":
            return create_model(config, "default")
        raise

def invoke_with_fallback(config: dict, agent: str, messages, tools=None):
    try:
        model = create_model(config, agent)
        return (model.bind_tools(tools) if tools is not None else model).invoke(messages)
    except Exception:
        if agent == "default":
            raise
        model = create_model(config, "default")
        return (model.bind_tools(tools) if tools is not None else model).invoke(messages)
