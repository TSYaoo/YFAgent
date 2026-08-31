from __future__ import annotations

import importlib
import os
from typing import Any

from ..errors import ConfigurationError, ModelError

_PLACEHOLDERS = {"", "YOUR_API_KEY", "YOUR_MODEL", "YOUR_MODEL_CLASS", "YOUR_EMBEDDING_CLASS", None}
_DEFAULT_FIELDS = {
    "model": "model",
    "api_key": "api_key",
    "base_url": "base_url",
    "temperature": "temperature",
    "max_tokens": "max_tokens",
    "timeout_seconds": "timeout",
    "max_retries": "max_retries",
}


def _resolve_secret(value, environment_name: str | None = None):
    if isinstance(value, str) and value.startswith("$"):
        name = value.removeprefix("${").removesuffix("}").removeprefix("$")
        return os.getenv(name)
    if value in _PLACEHOLDERS:
        return os.getenv(environment_name) if environment_name else None
    return value


def _merge_dict(base: dict, override: dict) -> dict:
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge_dict(result[key], value)
        else:
            result[key] = value
    return result


def _resolve_model_config(config: dict, key: str, visited: set[str] | None = None) -> dict:
    models = config.get("models", {})
    if key not in models:
        raise ConfigurationError(f"不存在模型配置：{key}", code="MODEL_CONFIG_NOT_FOUND")
    visited = visited or set()
    if key in visited:
        raise ConfigurationError(f"模型配置存在循环继承：{key}", code="MODEL_CONFIG_CYCLE")
    visited.add(key)
    item = dict(models[key] or {})
    parent = item.pop("extends", None)
    return _merge_dict(_resolve_model_config(config, parent, visited), item) if parent else item


def get_model_config(config: dict, agent_name: str) -> tuple[str, dict]:
    mapping = config.get("agent", {}).get("models", {})
    key = mapping.get(agent_name, agent_name)
    if key not in config.get("models", {}):
        key = "default"
    return key, _resolve_model_config(config, key)


def _import_class(path: str):
    if not path or ":" not in path or path in _PLACEHOLDERS:
        raise ConfigurationError("模型配置 use 必须是“Python模块:类名”", code="MODEL_CLASS_INVALID")
    module_name, class_name = path.split(":", 1)
    try:
        module = importlib.import_module(module_name)
        return getattr(module, class_name)
    except (ImportError, AttributeError) as exc:
        raise ConfigurationError(
            f"无法加载模型类 {path}，请安装对应 LangChain 集成包：{exc}",
            code="MODEL_CLASS_IMPORT_FAILED",
        ) from exc


def create_component(config: dict, agent_name: str):
    """按 use 动态创建聊天模型或 Embedding，不绑定任何模型厂商。"""
    key, item = get_model_config(config, agent_name)
    component_class = _import_class(str(item.get("use", "")))
    fields = _merge_dict(_DEFAULT_FIELDS, item.get("fields", {}))
    values = {
        "model": item.get("model"),
        "api_key": _resolve_secret(item.get("api_key"), item.get("api_key_env")),
        "base_url": _resolve_secret(item.get("base_url"), item.get("base_url_env")),
        "temperature": item.get("temperature"),
        "max_tokens": item.get("max_tokens"),
        "timeout_seconds": item.get("timeout_seconds"),
        "max_retries": item.get("max_retries"),
    }
    if values["model"] in _PLACEHOLDERS:
        raise ConfigurationError(f"模型配置 {key} 未填写 model", code="MODEL_NAME_MISSING", agent=agent_name)
    if item.get("requires_api_key", True) and not values["api_key"]:
        raise ConfigurationError(f"模型配置 {key} 没有可用 API Key", code="MODEL_API_KEY_MISSING", agent=agent_name)

    kwargs: dict[str, Any] = {}
    for logical_name, value in values.items():
        constructor_name = fields.get(logical_name)
        if constructor_name and value is not None and value != "":
            kwargs[constructor_name] = value
    kwargs.update(item.get("params", {}))
    try:
        return component_class(**kwargs)
    except Exception as exc:
        raise ConfigurationError(f"创建模型配置 {key} 失败：{exc}", code="MODEL_CREATE_FAILED", agent=agent_name) from exc


def create_model(config: dict, agent_name: str = "default"):
    model = create_component(config, agent_name)
    if not hasattr(model, "invoke"):
        raise ConfigurationError(f"Agent {agent_name} 配置的类不支持 invoke()", code="CHAT_MODEL_INTERFACE_INVALID")
    return model


def create_embedding_model(config: dict, agent_name: str = "embedding"):
    model = create_component(config, agent_name)
    if not hasattr(model, "embed_query"):
        raise ConfigurationError(f"模型配置 {agent_name} 不支持 embed_query()", code="EMBEDDING_INTERFACE_INVALID")
    return model


def invoke_with_fallback(config: dict, agent_name: str, messages, tools=None):
    failures = []
    candidates = [agent_name] if agent_name == "default" else [agent_name, "default"]
    used_keys = set()
    for candidate in candidates:
        try:
            key, _ = get_model_config(config, candidate)
            if key in used_keys:
                continue
            used_keys.add(key)
            model = create_model(config, candidate)
            target = model.bind_tools(tools) if tools else model
            return target.invoke(messages)
        except Exception as exc:
            failures.append(f"{candidate}: {exc}")
    raise ModelError("；".join(failures), code="MODEL_INVOKE_FAILED", agent=agent_name, recoverable=False)