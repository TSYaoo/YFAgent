def save_report(workspace, content: str, name: str = "report.md") -> str:
    return workspace.write_text(name, content)
