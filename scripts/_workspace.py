"""The folder that holds the repo checkout and the private data folders (firm-memory-*).

Derived at runtime so no home path is committed. Inside a git worktree under
<checkout>/.claude/worktrees/<name>, the main checkout's parent is used.
Override with FM_WORKSPACE.
"""
import os
from pathlib import Path


def workspace() -> Path:
    if os.environ.get("FM_WORKSPACE"):
        return Path(os.environ["FM_WORKSPACE"]).expanduser()
    repo = Path(__file__).resolve().parents[1]
    parts = repo.parts
    if ".claude" in parts and parts[parts.index(".claude") + 1:parts.index(".claude") + 2] == ("worktrees",):
        repo = Path(*parts[:parts.index(".claude")])
    return repo.parent


WORKSPACE = workspace()
