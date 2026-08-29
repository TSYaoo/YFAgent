def validate_report(content: str) -> tuple[bool, list[str]]:
    issues = []
    if not content.strip():
        issues.append("文档为空")
    return not issues, issues
