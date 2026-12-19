#!/usr/bin/env python3
"""
Install or update the AI Rules & Skills pack in a project, in one step.

    sh .agents/install.sh                          # .agents/ already copied into the project
    sh /path/to/pack/.agents/install.sh <project>  # copy the pack into <project>, then install

Steps, each safe to re-run:
  1. Copy this .agents/ into the project (only when a project path is given).
  2. Add or refresh the managed block in the project's AGENTS.md. Text outside the
     <!-- ai-rules:start --> ... <!-- ai-rules:end --> markers is never touched.
  3. Keep personal Claude Code settings out of git (.gitignore).
  4. Generate the tool adapters (sync.py). Existing project files are never overwritten.
  5. Validate (validate.py).
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent  # this .agents/ folder
BLOCK_FILE = PACK / "skills" / "project-kickoff" / "assets" / "AGENTS-block.md"
START, END = "<!-- ai-rules:start -->", "<!-- ai-rules:end -->"
GITIGNORE_LINE = ".claude/settings.local.json"


def say(msg: str) -> None:
    print(msg, flush=True)


def copy_pack(target: Path) -> None:
    dest = target / ".agents"
    if dest.resolve() == PACK:
        return
    existed = dest.exists()
    shutil.copytree(PACK, dest, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if existed:
        say("✓ updated .agents/ (files the pack has since dropped are not deleted; "
            "validate reports any that matter)")
    else:
        say("✓ copied .agents/ into the project")


def merge_agents_md(target: Path) -> None:
    path = target / "AGENTS.md"
    block = BLOCK_FILE.read_text(encoding="utf-8").strip()
    if not path.exists():
        path.write_bytes(f"# Agent Instructions\n\n{block}\n".encode("utf-8"))
        say("✓ created AGENTS.md")
        return

    raw = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    start, end = text.find(START), text.find(END)
    if start != -1 and end > start:
        new = text[:start] + block + text[end + len(END):]
        action = "refreshed the managed block in AGENTS.md (rest of the file untouched)"
    elif start == -1 and end == -1:
        new = text.rstrip("\n") + "\n\n" + block + "\n"
        action = "added the managed block to the end of your AGENTS.md (rest untouched)"
    else:
        say("! AGENTS.md has only one of the ai-rules markers; left untouched. "
            f"Fix the markers ({START} … {END}) and re-run.")
        return

    if new == text:
        say("✓ AGENTS.md already up to date")
        return
    if crlf:
        new = new.replace("\n", "\r\n")
    path.write_bytes(new.encode("utf-8"))
    say(f"✓ {action}")


def update_gitignore(target: Path) -> None:
    path = target / ".gitignore"
    if not path.exists() and not (target / ".git").exists():
        return  # not a git project; nothing to protect
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if GITIGNORE_LINE in text.splitlines():
        return
    sep = "" if not text or text.endswith("\n") else "\n"
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"{sep}\n# Personal Claude Code settings (ai-rules pack)\n{GITIGNORE_LINE}\n")
    say(f"✓ added {GITIGNORE_LINE} to .gitignore")


def run(script: str, target: Path) -> int:
    say(f"\n── {script} ──")
    return subprocess.run(
        [sys.executable, str(target / ".agents" / "scripts" / script)], cwd=target,
    ).returncode


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if a not in ("-h", "--help")]
    if len(args) != len(sys.argv[1:]):
        print(__doc__)
        return 0
    if len(args) > 1:
        say("usage: install.sh [project-path]")
        return 2

    target = Path(args[0]).resolve() if args else PACK.parent
    if not target.is_dir():
        say(f"error: {target} is not a folder")
        return 2

    say(f"Installing the AI Rules & Skills pack into {target}\n")
    copy_pack(target)
    merge_agents_md(target)
    update_gitignore(target)
    sync_rc = run("sync.py", target)
    validate_rc = run("validate.py", target)

    say("")
    if sync_rc == 0 and validate_rc == 0:
        say("Done. Active for Claude Code (.claude/), Cursor (.cursor/), Copilot "
            "(.github/), Windsurf, Cline, and any tool that reads AGENTS.md.")
        say("Commit the new files so everyone who clones the project gets them.")
        return 0
    say("Installed with problems: fix the CONFLICT or ERROR lines above, then run this script again.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
