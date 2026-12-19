# sync-to-hf-space-action

A GitHub Action that syncs a GitHub repository to a [Hugging Face Space](https://huggingface.co/spaces), powered by the [`huggingface_hub`](https://pypi.org/project/huggingface-hub/) Python library.

![license](https://img.shields.io/badge/license-Apache%202.0-blue.svg)

- Creates the Space automatically if it does not exist
- Uploads the repository (or a subdirectory) to the Space
- Optional mirror mode that deletes remote files missing locally
- Optional ignore patterns to exclude folders, files or globs from the upload

## Usage

Add a workflow file (e.g. `.github/workflows/sync.yml`) to the repository you want to sync:

```yaml
name: Sync to Hugging Face Space

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - name: Sync to Hugging Face Space
        uses: worm-holes/sync-to-hf-space-action@v1
        with:
          hf_token: ${{ secrets.HF_TOKEN }}
```

Then add `HF_TOKEN` to your repository secrets (Settings → Secrets and variables → Actions). The token needs **write access to Spaces**.

The action checks out the calling repository and, by default, syncs it to the Space `owner/repo-name` (assuming your Hugging Face username matches the GitHub owner). Set `space_id` explicitly if that is not the case.

## Inputs

| Input             | Required | Default                               | Description                                                                          |
| ----------------- | -------- | ------------------------------------- | ------------------------------------------------------------------------------------ |
| `hf_token`        | Yes      |                                       | Hugging Face API token with write access to the target Space                         |
| `space_id`        | No       | The calling repository (`owner/name`) | Target Space, e.g. `username/my-space`                                               |
| `space_sdk`       | No       | `static`                              | SDK for the Space: `gradio`, `streamlit`, `static` or `docker`                       |
| `source_dir`      | No       | `.`                                   | Directory inside the calling repository to upload                                    |
| `commit_message`  | No       | `Sync from GitHub Actions`            | Commit message for the sync commit on the Space                                      |
| `delete_unlisted` | No       | `false`                               | Set to `true` to delete files in the Space that do not exist locally (mirror sync)   |
| `ignore_patterns` | No       |                                       | Comma-separated glob patterns to exclude from the upload, e.g. `node_modules/,*.log` |

Patterns are fnmatch-style and match against file paths, with `*` crossing directory boundaries. End a pattern with `/` to exclude a whole directory (e.g. `node_modules/`). In mirror mode, ignored files are also removed from the Space if present.

## Examples

**Sync a Streamlit app to a custom Space:**

```yaml
- name: Sync to Hugging Face Space
  uses: worm-holes/sync-to-hf-space-action@v1
  with:
    hf_token: ${{ secrets.HF_TOKEN }}
    space_id: my-username/my-streamlit-app
    space_sdk: streamlit
```

**Sync only a subdirectory:**

```yaml
- name: Sync to Hugging Face Space
  uses: worm-holes/sync-to-hf-space-action@v1
  with:
    hf_token: ${{ secrets.HF_TOKEN }}
    source_dir: app
```

**Mirror sync (Space becomes an exact copy of the repository):**

```yaml
- name: Sync to Hugging Face Space
  uses: worm-holes/sync-to-hf-space-action@v1
  with:
    hf_token: ${{ secrets.HF_TOKEN }}
    delete_unlisted: 'true'
```

**Exclude files and folders from the sync:**

```yaml
- name: Sync to Hugging Face Space
  uses: worm-holes/sync-to-hf-space-action@v1
  with:
    hf_token: ${{ secrets.HF_TOKEN }}
    ignore_patterns: node_modules/,*.log,tests/
```

## How it works

`action.yml` defines a composite action that:

1. Checks out the calling repository
2. Sets up Python and installs `huggingface_hub`
3. Runs `sync.py`, which:
   - creates the Space if needed (`HfApi.create_repo`, `repo_type="space"`)
   - uploads the files (`HfApi.upload_folder`)
   - optionally deletes remote files not present locally

## Development

Run locally:

```bash
pip install -r requirements.txt
HF_TOKEN=... HF_SPACE_ID=username/space-name python sync.py
```

`sync.py` is configured via environment variables, which also makes it usable outside GitHub Actions:

| Variable             | Default                    | Description                              |
| -------------------- | -------------------------- | ---------------------------------------- |
| `HF_TOKEN`           | (required)                 | Hugging Face API token                   |
| `HF_SPACE_ID`        | (required)                 | Target Space, e.g. `username/space-name` |
| `HF_SPACE_SDK`       | `static`                   | SDK for the Space                        |
| `HF_SOURCE_DIR`      | `.`                        | Local directory to upload                |
| `HF_COMMIT_MESSAGE`  | `Sync from GitHub Actions` | Commit message                           |
| `HF_DELETE_UNLISTED` | `false`                    | `true` for mirror sync                   |
| `HF_IGNORE_PATTERNS` |                            | Comma-separated glob patterns to exclude |

## Releasing

Tag a version so others can pin it:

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
