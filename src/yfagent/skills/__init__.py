def load_skills(root):
    directory = root / "skills"
    return [p.read_text(encoding="utf-8") for p in directory.rglob("*.md")] if directory.exists() else []
