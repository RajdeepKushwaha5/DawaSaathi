"""Assemble the Hugging Face Space folder (app + package + catalogue data) and optionally upload it.

Usage:  python space/build.py                 # assemble into build/space
        python space/build.py --push          # assemble and upload to the Space repo
"""

from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "space"
SPACE = "rajdeepsingh67/dawasaathi"
PACKAGE_SKIP = {"predict.py", "docs_data.py", "eval_sets.py", "contamination.py", "report.py", "neuro_eval.py",
                "evaluate.py", "challenge.py"}
DATA = ["brands.csv", "janaushadhi_products.csv", "nppa_compendium_2022.txt", "SOURCES.md"]
EXAMPLES = ["val-00001.jpg", "val-00004.jpg", "val-00008.jpg", "val-00019.jpg"]


def assemble() -> Path:
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "dawasaathi").mkdir(parents=True)
    (OUT / "data" / "raw").mkdir(parents=True)
    (OUT / "examples").mkdir()
    for name in ("app.py", "reader.py", "requirements.txt", "packages.txt", "README.md"):
        shutil.copy(ROOT / "space" / name, OUT / name)
    for module in (ROOT / "dawasaathi").glob("*.py"):
        if module.name not in PACKAGE_SKIP:
            shutil.copy(module, OUT / "dawasaathi" / module.name)
    for name in DATA:
        shutil.copy(ROOT / "data" / "raw" / name, OUT / "data" / "raw" / name)
    for name in EXAMPLES:
        shutil.copy(ROOT / "data" / "samples" / name, OUT / "examples" / name)
    return OUT


def push(folder: Path) -> None:
    from huggingface_hub import HfApi
    api = HfApi(token=os.environ["HF_TOKEN"])
    api.create_repo(SPACE, repo_type="space", space_sdk="gradio", private=True, exist_ok=True)
    api.upload_folder(repo_id=SPACE, repo_type="space", folder_path=str(folder), commit_message="DawaSaathi demo")
    print("https://huggingface.co/spaces/" + SPACE)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--push", action="store_true")
    args = parser.parse_args()
    folder = assemble()
    print("assembled", folder, sorted(p.name for p in folder.iterdir()))
    if args.push:
        push(folder)


if __name__ == "__main__":
    main()
