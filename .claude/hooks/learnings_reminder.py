#!/usr/bin/env python3
"""Friendly reminder to push learnings to main.

Runs as a Claude Code hook on Stop and SessionStart. A "learning" is any change
under .claude/skills/ or brands/<brand>/intelligence/ that is not yet on
origin/main: uncommitted edits, untracked files, or commits on this branch that
main doesn't have. Generated ads under generation/ are gitignored and ignored here.

Stop: if the set of pending learnings changed since the last reminder, block the
stop once with a reason so Claude gives the user a short reminder. A fingerprint
in the worktree's .git dir keeps it from nagging on every turn.
SessionStart: if anything is pending, add it as context so Claude mentions it.
"""
import hashlib
import json
import os
import re
import subprocess
import sys

LEARNING = re.compile(r"^(\.claude/skills/|brands/[^/]+/intelligence/)")
BASE = "origin/main"
MAX_LISTED = 8


def git(*args):
    try:
        r = subprocess.run(["git", *args], capture_output=True, text=True, timeout=10)
    except Exception:
        return ""
    return r.stdout if r.returncode == 0 else ""


def pending_learnings():
    uncommitted = set()
    for line in git("status", "--porcelain", "-uall").splitlines():
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        if LEARNING.match(path):
            uncommitted.add(path)
    unmerged = {
        f for f in git("diff", "--name-only", f"{BASE}...HEAD").splitlines() if LEARNING.match(f)
    }
    return sorted(uncommitted), sorted(unmerged)


def fingerprint(uncommitted, unmerged):
    h = hashlib.sha1()
    h.update(git("rev-parse", "HEAD").encode())
    h.update("\n".join(uncommitted + ["|"] + unmerged).encode())
    if uncommitted:
        h.update(git("diff", "HEAD", "--", *uncommitted).encode())
        for p in uncommitted:
            try:
                h.update(str(os.path.getsize(p)).encode())
            except OSError:
                pass
    return h.hexdigest()


def describe(paths):
    shown = paths[:MAX_LISTED]
    extra = len(paths) - len(shown)
    text = ", ".join(shown)
    if extra > 0:
        text += f" and {extra} more"
    return text


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = {}
    event = payload.get("hook_event_name", "Stop")
    if event == "Stop" and payload.get("stop_hook_active"):
        return

    top = git("rev-parse", "--show-toplevel").strip()
    if not top:
        return
    os.chdir(top)

    uncommitted, unmerged = pending_learnings()
    if not uncommitted and not unmerged:
        return

    fp = fingerprint(uncommitted, unmerged)
    marker = os.path.join(git("rev-parse", "--git-dir").strip() or ".git", "learnings-reminder.sha")
    if event == "Stop":
        try:
            with open(marker) as f:
                if f.read().strip() == fp:
                    return
        except OSError:
            pass
        try:
            with open(marker, "w") as f:
                f.write(fp)
        except OSError:
            pass

    parts = []
    if uncommitted:
        parts.append(f"uncommitted: {describe(uncommitted)}")
    if unmerged:
        parts.append(f"committed here but not on main: {describe(unmerged)}")
    summary = "; ".join(parts)

    instruction = (
        "Learnings reminder (from the repo's push-cadence hook). Skill or brand-intelligence "
        f"changes are not on main yet. {summary}. "
        "Give the user one short, friendly reminder that these learnings should be pushed to main "
        "so the other workspaces get them and nothing lives only in this worktree. List the files "
        "briefly and offer to do it (commit, PR, merge, then fast-forward the open worktrees). "
        "Do not push without their go-ahead. Keep it to a few sentences, then stop."
    )

    if event == "Stop":
        print(json.dumps({"decision": "block", "reason": instruction}))
    else:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "SessionStart",
                        "additionalContext": instruction,
                    }
                }
            )
        )


if __name__ == "__main__":
    main()
