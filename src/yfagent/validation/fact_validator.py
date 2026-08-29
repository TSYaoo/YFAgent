def validate_facts(findings):
    issues = []
    for index, item in enumerate(findings or []):
        if not item.get("findings"): issues.append(f"第 {index + 1} 条结果为空")
    return {"valid": not issues, "issues": issues}
