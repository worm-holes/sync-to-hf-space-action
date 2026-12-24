#!/usr/bin/env python3
"""Sync a local directory to a Hugging Face repo (Space, Dataset or Model)."""

import os
import re
import sys
import fnmatch
import traceback

from huggingface_hub import CommitInfo, CommitOperationAdd, CommitOperationDelete, HfApi

# Never uploaded nor deleted, in addition to any user-provided patterns.
DEFAULT_IGNORE_PATTERNS = ["README.md", "LICENSE", "requirements.txt", ".git*"]

REPO_TYPES = ("space", "dataset", "model")


def _env(name, default=None, required=False):
    value = os.environ.get(name, default)
    if required and not value:
        print(f"::error::Required environment variable '{name}' is not set.")
        sys.exit(1)

    return value


def _split_patterns(raw):
    if not raw:
        return []

    return [p.strip() for p in re.split(r"[,\n]", raw) if p.strip()]


def _is_ignored(path, patterns: list[str]):
    for pattern in patterns:
        pattern = pattern.replace("\\", "/")
        if pattern.endswith("/"):
            pattern += "*"  # same directory expansion as huggingface_hub
        if fnmatch.fnmatchcase(path, pattern):
            return True

    return False


def _local_files(source_dir, ignore_patterns):
    files = []
    for root, _, names in os.walk(source_dir):
        for name in names:
            full: str = os.path.join(root, name)
            rel = os.path.relpath(full, source_dir).replace("\\", "/")
            if not _is_ignored(rel, ignore_patterns):
                files.append(rel)

    return sorted(files)


def _repo_url(repo_type, repo_id):
    if repo_type == "space":
        return f"https://huggingface.co/spaces/{repo_id}"
    if repo_type == "dataset":
        return f"https://huggingface.co/datasets/{repo_id}"

    return f"https://huggingface.co/{repo_id}"


def main():
    token = _env("HF_TOKEN", required=True)
    repo_id = _env("HF_REPO_ID", os.getenv("GITHUB_REPOSITORY"))
    repo_type = _env("HF_REPO_TYPE", required=True)
    space_sdk = _env("HF_SPACE_SDK", "static")
    source_dir = _env("HF_SOURCE_DIR", ".")
    commit_message = _env("HF_COMMIT_MESSAGE", "Sync from GitHub Actions")
    delete_unlisted = _env("HF_DELETE_UNLISTED", "true").strip().lower() in (
        "1",
        "true",
        "yes",
    )

    if not repo_id:
        print("::error::Required environment variable 'HF_REPO_ID' is not set.")
        sys.exit(1)

    if repo_type not in REPO_TYPES:
        print(
            f"::error::Invalid repo_type '{repo_type}'; must be one of {', '.join(REPO_TYPES)}."
        )
        sys.exit(1)

    source_dir = os.path.abspath(source_dir)
    if not os.path.isdir(source_dir):
        print(f"::error::Source directory not found: {source_dir}")
        sys.exit(1)

    ignore_patterns = DEFAULT_IGNORE_PATTERNS + _split_patterns(
        _env("HF_IGNORE_PATTERNS", "")
    )
    local_files = _local_files(source_dir, ignore_patterns)
    api = HfApi(token=token)

    sdk_info = f" (sdk={space_sdk})" if repo_type == "space" else ""
    print(f"Ensuring {repo_type} repo exists: {repo_id}{sdk_info}")
    create_kwargs = {"repo_id": repo_id, "repo_type": repo_type, "exist_ok": True}
    if repo_type == "space":
        create_kwargs["space_sdk"] = space_sdk
    api.create_repo(**create_kwargs)

    remote_files = set(api.list_repo_files(repo_id=repo_id, repo_type=repo_type))
    operations = [
        CommitOperationAdd(
            path_in_repo=rel, path_or_fileobj=os.path.join(source_dir, rel)
        )
        for rel in local_files
    ]
    if delete_unlisted:
        # Files matching the ignore patterns are protected: never uploaded and
        # never deleted from the remote repo (e.g. its README.md or .gitattributes).
        protected = {rel for rel in remote_files if _is_ignored(rel, ignore_patterns)}
        operations += [
            CommitOperationDelete(path_in_repo=rel)
            for rel in sorted(remote_files - set(local_files) - protected)
        ]

    if not operations:
        print("No files to sync after applying ignore patterns; skipping upload.")
        return

    head_before = api.repo_info(repo_id=repo_id, repo_type=repo_type).sha
    print(f"Ignore patterns: {', '.join(ignore_patterns)}")
    print(
        f"Syncing '{source_dir}' -> {repo_type} '{repo_id}' (mirror sync: {delete_unlisted})"
    )
    # create_commit drops no-op operations (files whose content already matches
    # the remote) and returns the current head commit without creating an empty
    # commit when nothing changed.
    commit: CommitInfo = api.create_commit(
        repo_id=repo_id,
        repo_type=repo_type,
        operations=operations,
        commit_message=commit_message,
    )
    url = _repo_url(repo_type, repo_id)
    if commit.oid == head_before:
        print(f"No changes detected; skipped. {repo_type} repo: {url}")
        return

    print(f"Done. {repo_type} repo: {url} (commit {commit.oid})")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"::error::Sync failed: {exc}")
        traceback.print_exc()
        sys.exit(1)
