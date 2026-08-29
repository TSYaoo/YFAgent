class YFAgentError(Exception):
    """所有可预期业务错误的统一基类。"""
    def __init__(self, message: str, code: str = "YFAGENT_ERROR", agent: str | None = None, recoverable: bool = True):
        super().__init__(message)
        self.message, self.code, self.agent, self.recoverable = message, code, agent, recoverable
    def to_dict(self):
        return {"error": self.message, "code": self.code, "agent": self.agent, "recoverable": self.recoverable}

class ConfigurationError(YFAgentError): pass
class ModelError(YFAgentError): pass
class ToolError(YFAgentError): pass
class MCPError(YFAgentError): pass
class MemoryError(YFAgentError): pass
class ValidationError(YFAgentError): pass

__all__ = ["YFAgentError", "ConfigurationError", "ModelError", "ToolError", "MCPError", "MemoryError", "ValidationError"]
