#!/usr/bin/env python3
"""Sync a local directory to a Hugging Face Space using huggingface_hub."""

import os
import re
import sys
import traceback
from huggingface_hub import HfApi


def _env(name, default=None, required=False):
    value = os.environ.get(name, default)
    if required and not value:
        print(f"::error::Required environment variable '{name}' is not set.")
        sys.exit(1)
    return value


def _split_patterns(raw):
    if not raw:
        return None
    return [p.strip() for p in re.split(r"[,\n]", raw) if p.strip()]


def main():
    token = _env("HF_TOKEN", required=True)
    space_id = _env("HF_SPACE_ID", required=True)
    space_sdk = _env("HF_SPACE_SDK", "static")
    source_dir = _env("HF_SOURCE_DIR", ".")
    commit_message = _env("HF_COMMIT_MESSAGE", "Sync from GitHub Actions")
    delete_unlisted = _env("HF_DELETE_UNLISTED", "false").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    ignore_patterns = _split_patterns(_env("HF_IGNORE_PATTERNS", ""))

    source_dir = os.path.abspath(source_dir)
    if not os.path.isdir(source_dir):
        print(f"::error::Source directory not found: {source_dir}")
        sys.exit(1)

    api = HfApi(token=token)

    print(f"Ensuring Space exists: {space_id} (sdk={space_sdk})")
    api.create_repo(
        repo_id=space_id,
        repo_type="space",
        space_sdk=space_sdk,
        exist_ok=True,
    )

    print(
        f"Uploading '{source_dir}' -> Space '{space_id}'"
        f" (mirror sync: {delete_unlisted})"
    )
    if ignore_patterns:
        print(f"Ignoring patterns: {', '.join(ignore_patterns)}")
    commit = api.upload_folder(
        folder_path=source_dir,
        repo_id=space_id,
        repo_type="space",
        commit_message=commit_message,
        ignore_patterns=ignore_patterns,
        delete_patterns="*" if delete_unlisted else None,
    )

    print(
        f"Done. Space: https://huggingface.co/spaces/{space_id} (commit {commit.oid})"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"::error::Sync failed: {exc}")
        traceback.print_exc()
        sys.exit(1)
