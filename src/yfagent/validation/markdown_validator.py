def validate_markdown(text):
    issues = []
    if not isinstance(text, str) or not text.strip(): issues.append("文档为空")
    if isinstance(text, str) and not text.lstrip().startswith("#"): issues.append("缺少一级标题")
    return {"valid": not issues, "issues": issues}
