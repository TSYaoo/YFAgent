import sys
from pathlib import Path

from yfagent.mcp import MCPManager


def test_external_program_is_registered_as_tool(tmp_path):
    server = Path(__file__).parents[1] / "examples" / "sqlite_mcp_server.py"
    manager = MCPManager({
        "enabled": True,
        "servers": [{
            "name": "sqlite",
            "command": sys.executable,
            "args": [str(server)],
            "env": {"SQLITE_DB": str(tmp_path / "test.db")},
            "timeout_seconds": 5,
        }],
    })
    tools = manager.discover_tools()
    assert [tool.name for tool in tools] == ["sqlite_query"]
    assert tools[0].invoke({"sql": "SELECT 1"}) == "[[1]]"
    manager.close()