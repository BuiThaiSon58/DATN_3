"""Load workspace configuration independently of the benchmark snapshots."""

from pathlib import Path
import os

import yaml


ROOT = Path(__file__).resolve().parents[1]


def profile(name: str) -> dict:
    path = ROOT / "configs" / f"{name}.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected a configuration mapping in {path}")
    return data


def repo_path(value: str | Path) -> Path:
    return (ROOT / value).resolve()


def ocr_settings() -> dict:
    settings = profile("parsing")
    executable = os.getenv("SGSTR_TESSERACT_CMD") or settings["tesseract_cmd"]
    if executable and not Path(executable).is_file() and not os.getenv("SGSTR_TESSERACT_CMD"):
        executable = "tesseract"
    tessdata = os.getenv("TESSDATA_PREFIX") or repo_path(settings["tessdata_dir"])
    return dict(
        ocr_dpi=int(settings["ocr_dpi"]), ocr_languages=tuple(settings["ocr_languages"]),
        tesseract_cmd=executable, tessdata_dir=str(tessdata),
    )
