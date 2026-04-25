"""Ralph Wiggum Stop Hook - Gold Tier Autonomous Loop

Intercepts Claude's exit. If pending work exists in the vault,
blocks exit and re-injects a prompt so Claude keeps working.

How it works:
- Claude tries to stop
- This hook runs
- Checks /Inbox and /Needs_Action for unprocessed items
- If items found: exit code 2 → Claude gets re-injected prompt, keeps looping
- If all clear: exit code 0 → Claude stops normally

Named after Ralph Wiggum from The Simpsons: "I'm a little worried about this..."
He keeps going no matter what.
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime

# Fix Unicode encoding on Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# Vault path = parent of .claude/
VAULT_PATH = Path(__file__).parent.parent.parent


def check_pending_work() -> dict:
    """Check all folders for pending work. Returns summary."""
    pending = {
        "inbox": [],
        "needs_action": [],
        "approvals_pending": [],
    }

    # Check /Inbox
    inbox = VAULT_PATH / "Inbox"
    if inbox.exists():
        pending["inbox"] = [f.name for f in inbox.glob("*.md")]

    # Check /Needs_Action
    needs_action = VAULT_PATH / "Needs_Action"
    if needs_action.exists():
        pending["needs_action"] = [f.name for f in needs_action.glob("*.md")]

    # Check /Approvals/Pending
    approvals = VAULT_PATH / "Approvals" / "Pending"
    if approvals.exists():
        pending["approvals_pending"] = [f.name for f in approvals.glob("*.md")]

    return pending


def log_loop_iteration(iteration: int, reason: str):
    """Log the Ralph Wiggum loop iteration."""
    logs_dir = VAULT_PATH / "Logs"
    logs_dir.mkdir(exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = logs_dir / f"{today}.md"
    entry = f"- [{datetime.now().strftime('%H:%M:%S')}] **ralph_wiggum** loop #{iteration}: {reason}\n"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(entry)


def build_prompt(pending: dict, iteration: int) -> str:
    """Build the re-injection prompt for Claude."""
    lines = [f"[Ralph Wiggum Loop #{iteration}] Pending work detected. Keep going!\n"]

    if pending["inbox"]:
        lines.append(f"[INBOX] /Inbox has {len(pending['inbox'])} unprocessed item(s):")
        for item in pending["inbox"][:5]:
            lines.append(f"   - {item}")
        lines.append("   → Run /process-inbox to handle these.\n")

    if pending["needs_action"]:
        lines.append(f"[ACTION] /Needs_Action has {len(pending['needs_action'])} item(s) ready to execute:")
        for item in pending["needs_action"][:5]:
            lines.append(f"   - {item}")
        lines.append("   → Review each plan and execute the required actions.\n")

    if pending["approvals_pending"]:
        lines.append(f"[APPROVAL] /Approvals/Pending has {len(pending['approvals_pending'])} item(s) awaiting human review:")
        for item in pending["approvals_pending"][:5]:
            lines.append(f"   - {item}")
        lines.append("   → These require human approval before proceeding.\n")

    lines.append("Continue working until all items are processed and moved to /Done.")
    lines.append("When all folders are clear, your task is complete.")

    return "\n".join(lines)


def main():
    # Read input from Claude Code (JSON via stdin)
    try:
        input_data = json.loads(sys.stdin.read())
    except Exception:
        input_data = {}

    # Get iteration count from environment (set by orchestrator or default)
    iteration = int(os.getenv("RALPH_ITERATION", "1"))
    max_iterations = int(os.getenv("RALPH_MAX_ITERATIONS", "10"))

    # Safety: don't loop forever
    if iteration > max_iterations:
        sys.stdout.write(f"[Ralph Wiggum] Max iterations ({max_iterations}) reached. Stopping.\n")
        sys.exit(0)

    # Check if stop_hook_active to avoid recursive loops
    stop_hook_active = input_data.get("stop_hook_active", False)
    if stop_hook_active:
        # Already in a stop hook loop, let it through to prevent infinite recursion
        sys.exit(0)

    # Check for pending work
    pending = check_pending_work()
    total_pending = len(pending["inbox"]) + len(pending["needs_action"])

    if total_pending == 0:
        # All clear - allow Claude to stop
        sys.stdout.write("[Ralph Wiggum] All clear! No pending work. Stopping.\n")
        log_loop_iteration(iteration, "All clear - no pending work")
        sys.exit(0)
    else:
        # Work remains - block exit and re-inject prompt
        prompt = build_prompt(pending, iteration)
        log_loop_iteration(iteration, f"{total_pending} pending items found")
        os.environ["RALPH_ITERATION"] = str(iteration + 1)
        sys.stdout.write(prompt)
        sys.exit(2)  # Exit code 2 = block stop, re-inject stdout as new user message


if __name__ == "__main__":
    main()
