from pathlib import Path
import os
import re
import yaml
from dotenv import load_dotenv

def load_config(root: Path) -> dict:
    load_dotenv(root / ".env")
    path = root / "conf.yaml"
    config = yaml.safe_load(path.read_text(encoding="utf-8")) or {} if path.exists() else {}
    def interpolate(value):
        if isinstance(value, str):
            return re.sub(r"\$\{([^}]+)\}", lambda m: os.getenv(m.group(1), m.group(0)), value)
        if isinstance(value, dict): return {k: interpolate(v) for k, v in value.items()}
        if isinstance(value, list): return [interpolate(v) for v in value]
        return value
    return interpolate(config)
