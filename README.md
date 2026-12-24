# sync-to-hf-action

A GitHub Action that syncs a GitHub repository to Hugging Face — a [Space](https://huggingface.co/spaces), a [Dataset](https://huggingface.co/datasets) or a [Model](https://huggingface.co/models) — powered by the [`huggingface_hub`](https://pypi.org/project/huggingface-hub/) Python library.

![license](https://img.shields.io/badge/license-Apache%202.0-blue.svg)

- Creates the target repo automatically if it does not exist
- Supports `space`, `dataset` and `model` repo types
- Uploads the repository (or a subdirectory)
- Skips the sync entirely (no empty commits) when there are no changes
- Mirror sync by default: deletes remote files that are missing locally (opt out with `delete_unlisted: 'false'`)
- Ignore patterns for folders, files or globs (`README.md`, `LICENSE`, `requirements.txt`, `.git*` by default)
- Ignored files are protected: never uploaded, and never deleted from the remote repo (even in mirror sync)

## Usage

Add a workflow file (e.g. `.github/workflows/sync.yml`) to the repository you want to sync:

```yaml
name: Sync to Hugging Face

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - name: Sync to Hugging Face
        uses: worm-holes/sync-to-hf-action@main
        with:
          hf_token: ${{ secrets.HF_TOKEN }}
          repo_type: space
```

Then add `HF_TOKEN` to your repository secrets (Settings → Secrets and variables → Actions). The token needs **write access** to the target repo type.

The examples use `@main`, which works on a public repository without any tag or release. Pin a git tag (e.g. `v1`) or a commit SHA for stability — see [Releasing](#releasing).

The action checks out the calling repository and, by default, mirror-syncs it to the repo `owner/repo-name` of the given `repo_type` (assuming your Hugging Face username matches the GitHub owner). Set `repo_id` explicitly if that is not the case.

## Inputs

| Input             | Required | Default                               | Description                                                                                                                           |
| ----------------- | -------- | ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `hf_token`        | Yes      |                                       | Hugging Face API token with write access to the target repo                                                                           |
| `repo_type`       | Yes      |                                       | Target repo type: `space`, `dataset` or `model`                                                                                       |
| `repo_id`         | No       | The calling repository (`owner/name`) | Target repo, e.g. `username/my-space`                                                                                                 |
| `space_sdk`       | No       | `static`                              | SDK for the Space (ignored unless `repo_type` is `space`): `gradio`, `streamlit`, `static` or `docker`                                |
| `source_dir`      | No       | `.`                                   | Directory inside the calling repository to upload                                                                                     |
| `commit_message`  | No       | `Sync from GitHub Actions`            | Commit message for the sync commit on the target repo                                                                                 |
| `delete_unlisted` | No       | `true`                                | Set to `false` to keep files in the target repo that do not exist locally (mirror sync is on by default)                              |
| `ignore_patterns` | No       |                                       | Extra comma-separated glob patterns to exclude, on top of the built-in defaults (`README.md`, `LICENSE`, `requirements.txt`, `.git*`) |

Patterns are fnmatch-style and match against file paths, with `*` crossing directory boundaries. End a pattern with `/` to exclude a whole directory (e.g. `node_modules/`). The built-in defaults always apply. Files matching any pattern are protected: they are never uploaded and, in mirror sync, never deleted from the remote repo.

## Examples

**Sync a Streamlit app to a custom Space:**

```yaml
- name: Sync to Hugging Face
  uses: worm-holes/sync-to-hf-action@main
  with:
    hf_token: ${{ secrets.HF_TOKEN }}
    repo_type: space
    repo_id: my-username/my-streamlit-app
    space_sdk: streamlit
```

**Sync a dataset:**

```yaml
- name: Sync to Hugging Face
  uses: worm-holes/sync-to-hf-action@main
  with:
    hf_token: ${{ secrets.HF_TOKEN }}
    repo_type: dataset
    repo_id: my-username/my-dataset
```

**Sync a model:**

```yaml
- name: Sync to Hugging Face
  uses: worm-holes/sync-to-hf-action@main
  with:
    hf_token: ${{ secrets.HF_TOKEN }}
    repo_type: model
    repo_id: my-username/my-model
```

**Sync only a subdirectory:**

```yaml
- name: Sync to Hugging Face
  uses: worm-holes/sync-to-hf-action@main
  with:
    hf_token: ${{ secrets.HF_TOKEN }}
    repo_type: space
    source_dir: app
```

**Keep remote-only files (disable mirror sync):**

```yaml
- name: Sync to Hugging Face
  uses: worm-holes/sync-to-hf-action@main
  with:
    hf_token: ${{ secrets.HF_TOKEN }}
    repo_type: space
    delete_unlisted: 'false'
```

**Exclude additional files and folders from the sync:**

```yaml
- name: Sync to Hugging Face
  uses: worm-holes/sync-to-hf-action@main
  with:
    hf_token: ${{ secrets.HF_TOKEN }}
    repo_type: space
    ignore_patterns: node_modules/,*.log,tests/
```

## How it works

`action.yml` defines a composite action that:

1. Checks out the calling repository
2. Sets up Python and installs `huggingface_hub`
3. Runs `sync.py`, which:
   - creates the target repo if needed (`HfApi.create_repo`, with the given `repo_type` and Space SDK)
   - compares the local files with the remote repo and commits additions, updates and deletions in a single commit (`HfApi.create_commit`)
   - skips the sync entirely when nothing changed (no empty commits)
   - deletes remote files not present locally (mirror sync, on by default), except files matching the ignore patterns

## Development

Run locally:

```bash
pip install -r requirements.txt
HF_TOKEN=... HF_REPO_TYPE=space HF_REPO_ID=username/my-space python sync.py
```

`sync.py` is configured via environment variables, which also makes it usable outside GitHub Actions:

| Variable             | Default                    | Description                                                                                                 |
| -------------------- | -------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `HF_TOKEN`           | (required)                 | Hugging Face API token                                                                                      |
| `HF_REPO_TYPE`       | (required)                 | Target repo type: `space`, `dataset` or `model`                                                             |
| `HF_REPO_ID`         | `$GITHUB_REPOSITORY`       | Target repo, e.g. `username/my-space`                                                                       |
| `HF_SPACE_SDK`       | `static`                   | SDK for the Space (ignored unless `HF_REPO_TYPE` is `space`)                                                |
| `HF_SOURCE_DIR`      | `.`                        | Local directory to upload                                                                                   |
| `HF_COMMIT_MESSAGE`  | `Sync from GitHub Actions` | Commit message                                                                                              |
| `HF_DELETE_UNLISTED` | `true`                     | `false` to keep remote-only files                                                                           |
| `HF_IGNORE_PATTERNS` |                            | Extra comma-separated glob patterns; built-in defaults: `README.md`, `LICENSE`, `requirements.txt`, `.git*` |

## Releasing

No tag or release is required to use the action: on a public repository, workflows can reference any branch or commit SHA, e.g. `uses: worm-holes/sync-to-hf-action@main`.

Tag a version for stability (so updates don't move under your workflows):

```bash
git tag v1
git push origin v1
```

To move an existing tag to a newer commit:

```bash
git tag -fa v1 -m "Update v1"
git push origin v1 --force
```

## License

[Apache License 2.0](LICENSE)
