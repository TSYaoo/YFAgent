from langchain_core.tools import StructuredTool
def mcp_tool_to_langchain(name, description, handler):
    return StructuredTool.from_function(handler, name=name, description=description)
