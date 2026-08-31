import sys
import types

from yfagent.config.models import create_model, get_model_config


class FakeChatModel:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
    def invoke(self, messages):
        return messages


def test_model_class_is_loaded_from_use_without_provider_binding(monkeypatch):
    module = types.ModuleType("fake_langchain_provider")
    module.FakeChatModel = FakeChatModel
    monkeypatch.setitem(sys.modules, "fake_langchain_provider", module)
    config = {
        "models": {
            "default": {
                "use": "fake_langchain_provider:FakeChatModel",
                "model": "any-model",
                "api_key": "any-key",
                "base_url": "https://example.test",
                "params": {"custom_option": 7},
            },
            "chat": {"extends": "default", "temperature": 0.3},
        },
        "agent": {"models": {"chat": "chat"}},
    }
    key, item = get_model_config(config, "chat")
    model = create_model(config, "chat")
    assert key == "chat"
    assert item["use"] == "fake_langchain_provider:FakeChatModel"
    assert model.kwargs["model"] == "any-model"
    assert model.kwargs["custom_option"] == 7
    assert model.kwargs["temperature"] == 0.3