from pathlib import Path
def load_skill_files(directory: Path):
    return {p.stem:p.read_text(encoding="utf-8") for p in directory.rglob("*.md")} if directory.exists() else {}
