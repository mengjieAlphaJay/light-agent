"""Load YAML or Markdown prompts for prompt-driven agents."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml


DEFAULT_TASK_PROMPT = "User Request: {{ task }}"

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*(?:\n|$)", re.DOTALL)


def load_prompt_bundle(
    prompt_path: str | Path,
    *,
    default_task_prompt: str = DEFAULT_TASK_PROMPT,
) -> dict[str, Any]:
    """Load a prompt bundle from YAML or Markdown.

    YAML files should provide `system_prompt` and may provide `task_prompt`.
    Markdown files use the body as `system_prompt`; optional frontmatter is
    parsed as metadata. Markdown defaults to `default_task_prompt` unless
    frontmatter provides `task_prompt`.
    """
    path = Path(prompt_path)
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")

    suffix = path.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        return _load_yaml_prompt_bundle(path, default_task_prompt=default_task_prompt)
    if suffix == ".md":
        return _load_markdown_prompt_bundle(path, default_task_prompt=default_task_prompt)

    raise ValueError(f"Unsupported prompt format: {path.suffix}")


def _load_yaml_prompt_bundle(path: Path, *, default_task_prompt: str) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(payload, dict):
        raise ValueError(f"Prompt YAML must contain a mapping: {path}")
    if "system_prompt" not in payload:
        raise ValueError(f"Prompt YAML must define 'system_prompt': {path}")

    payload.setdefault("task_prompt", default_task_prompt)
    payload.setdefault("metadata", {})
    payload["source_format"] = "yaml"
    return payload


def _load_markdown_prompt_bundle(path: Path, *, default_task_prompt: str) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    metadata, body = _parse_markdown_frontmatter(text)

    task_prompt = metadata.get("task_prompt") or metadata.get("taskPrompt") or default_task_prompt
    return {
        "system_prompt": body.strip(),
        "task_prompt": task_prompt,
        "metadata": metadata,
        "source_format": "markdown",
    }


def _parse_markdown_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return {}, text

    raw_metadata = yaml.safe_load(match.group(1)) or {}
    if not isinstance(raw_metadata, dict):
        raise ValueError("Markdown frontmatter must be a mapping")

    body = text[match.end() :]
    return raw_metadata, body
