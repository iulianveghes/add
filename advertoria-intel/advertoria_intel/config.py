import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(path: Path) -> None:
    """Minimal .env loader (no external dependency). Existing env vars win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass
class Settings:
    advertoria_token: str
    advertoria_base_url: str
    ahrefs_api_key: str
    target_country: str
    data_dir: Path
    output_dir: Path


def get_settings(root: Path) -> Settings:
    load_dotenv(root / ".env")
    return Settings(
        advertoria_token=os.environ.get("ADVERTORIA_TOKEN", ""),
        advertoria_base_url=os.environ.get("ADVERTORIA_BASE_URL", "https://app.advertoria.ro").rstrip("/"),
        ahrefs_api_key=os.environ.get("AHREFS_API_KEY", ""),
        target_country=os.environ.get("TARGET_COUNTRY", "RO").upper(),
        data_dir=root / "data",
        output_dir=root / "output",
    )
