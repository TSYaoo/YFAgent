import pytest

from yfagent.workspace import TaskWorkspace


def test_workspace_rejects_path_traversal(tmp_path):
    workspace = TaskWorkspace(tmp_path)
    with pytest.raises(ValueError):
        workspace.write_text("../outside.txt", "bad")