# Skill: /ralph-wiggum

Activate the Ralph Wiggum autonomous loop — Claude keeps working until ALL pending items are processed and moved to /Done.

## When to use
- User types `/ralph-wiggum`
- Orchestrator triggers autonomous processing session
- User wants Claude to fully clear the inbox without manual prompting

## How it works
The Stop hook (`.claude/hooks/ralph_wiggum.py`) intercepts Claude's exit signal.
If pending work exists in /Inbox or /Needs_Action, it blocks the exit and re-injects
a prompt. Claude keeps looping until all folders are clear.

## Steps

1. **Check current state** of all folders:
   - /Inbox — unprocessed raw items
   - /Needs_Action — items ready to execute
   - /Approvals/Pending — awaiting human review

2. **Process /Inbox first** using /process-inbox logic:
   - Read each item → create Plan in /Plans → move to /Needs_Action

3. **Execute /Needs_Action items** one by one:
   - Read the plan → execute required actions via MCP
   - Sensitive actions → create approval request in /Approvals/Pending
   - Normal actions → execute → move to /Done

4. **Update Dashboard** after each batch

5. **Log every action** in /Logs/YYYY-MM-DD.md

6. **Stop hook checks** after each cycle:
   - Items still pending → loop continues (exit code 2)
   - All clear → Claude stops (exit code 0)

## Safety limits
- Max 10 iterations (RALPH_MAX_ITERATIONS env var)
- Approvals/Pending items are NOT auto-executed (require human)
- Each loop is logged with iteration number

## Notes
- Named after Ralph Wiggum: keeps going no matter what
- File movement to /Done is the completion signal
- Human approval items pause the loop naturally
