"""
=============================================================
  SKILL 1: Basic File Handler
  AI Employee Project - Bronze Tier
=============================================================
  Trigger:  @Basic File Handler
  Purpose:  Read .md files from /Needs_Action, summarize,
            create plans, and move completed files to /Done.
  Rule:     Always checks Company_Handbook.md before acting.
=============================================================
"""

import os
import shutil
import glob
from datetime import datetime

# ── Paths ───────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEEDS_ACTION = os.path.join(BASE_DIR, "Needs_Action")
PLANS_DIR = os.path.join(BASE_DIR, "Plans")
DONE_DIR = os.path.join(BASE_DIR, "Done")
LOGS_DIR = os.path.join(BASE_DIR, "Logs")
HANDBOOK = os.path.join(BASE_DIR, "Company_Handbook.md")


# ── Step 1: Load Company Handbook Rules ─────────────────────
def load_handbook_rules():
    """Always reference Company_Handbook.md rules before any action."""
    if not os.path.exists(HANDBOOK):
        print("[WARNING] Company_Handbook.md not found. Proceeding with defaults.")
        return []

    rules = []
    with open(HANDBOOK, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if stripped.startswith("- "):
                rules.append(stripped[2:])

    print("─" * 50)
    print("[HANDBOOK] Rules loaded before action:")
    for i, rule in enumerate(rules, 1):
        print(f"  Rule {i}: {rule}")
    print("─" * 50)
    return rules


# ── Step 2: Read & Summarize .md Files ──────────────────────
def read_and_summarize(filepath):
    """Read a .md file from /Needs_Action and summarize its content."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    filename = os.path.basename(filepath)
    lines = [l.strip() for l in content.strip().splitlines() if l.strip()]
    title = lines[0].replace("# ", "") if lines else "Untitled"
    line_count = len(lines)

    summary = {
        "filename": filename,
        "title": title,
        "line_count": line_count,
        "preview": lines[1] if len(lines) > 1 else "(no body content)",
        "full_content": content,
    }

    print(f"\n[SUMMARY] {filename}")
    print(f"  Title:    {summary['title']}")
    print(f"  Lines:    {summary['line_count']}")
    print(f"  Preview:  {summary['preview']}")
    return summary


# ── Step 3: Write Plan.md with Checkboxes ───────────────────
def write_plan(summaries, rules):
    """Write Plan.md in /Plans with simple checkboxes for next steps."""
    os.makedirs(PLANS_DIR, exist_ok=True)
    plan_path = os.path.join(PLANS_DIR, "Plan.md")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(plan_path, "w", encoding="utf-8") as f:
        f.write(f"# Action Plan\n\n")
        f.write(f"Generated: {timestamp}\n\n")

        # Handbook rules reminder
        f.write("## Handbook Rules (Applied)\n\n")
        for rule in rules:
            f.write(f"- {rule}\n")
        f.write("\n")

        # Checklist per file
        f.write("## Next Steps\n\n")
        for s in summaries:
            f.write(f"### {s['filename']}\n\n")
            f.write(f"- [ ] Review content: \"{s['title']}\"\n")
            f.write(f"- [ ] Verify handbook compliance\n")

            # Flag payments > $500 per handbook
            if any(kw in s["full_content"].lower() for kw in ["payment", "invoice", "$", "transfer"]):
                f.write(f"- [ ] CHECK: Possible payment detected — flag if > $500\n")

            f.write(f"- [ ] Process and complete task\n")
            f.write(f"- [ ] Move to /Done\n\n")

    print(f"\n[PLAN] Written to: {plan_path}")
    return plan_path


# ── Step 4: Move Completed Files to /Done ───────────────────
def move_to_done(filepath):
    """Move a completed file from /Needs_Action to /Done."""
    os.makedirs(DONE_DIR, exist_ok=True)
    filename = os.path.basename(filepath)
    dest = os.path.join(DONE_DIR, filename)

    # Avoid overwriting — add timestamp if file exists
    if os.path.exists(dest):
        name, ext = os.path.splitext(filename)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = os.path.join(DONE_DIR, f"{name}_{timestamp}{ext}")

    shutil.move(filepath, dest)
    print(f"[MOVED] {filepath}")
    print(f"    --> {dest}")
    return dest


# ── Step 5: Log the Action ─────────────────────────────────
def log_action(message):
    """Append an entry to the activity log."""
    os.makedirs(LOGS_DIR, exist_ok=True)
    log_path = os.path.join(LOGS_DIR, "activity.log")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\n")


# ── Main Entry Point ───────────────────────────────────────
def run():
    """Main handler — processes all .md files in /Needs_Action."""
    print("=" * 55)
    print("  @Basic File Handler — Starting")
    print("=" * 55)

    # Step 1: Always load rules first
    rules = load_handbook_rules()

    # Step 2: Find all .md files in /Needs_Action
    pattern = os.path.join(NEEDS_ACTION, "*.md")
    files = sorted(glob.glob(pattern))

    if not files:
        print("\n[INFO] No .md files found in /Needs_Action. Nothing to process.")
        log_action("Basic File Handler ran — no files to process.")
        return

    print(f"\n[FOUND] {len(files)} file(s) in /Needs_Action\n")

    # Step 3: Read & summarize each file
    summaries = []
    for filepath in files:
        summary = read_and_summarize(filepath)
        summaries.append(summary)

    # Step 4: Write Plan.md
    plan_path = write_plan(summaries, rules)

    # Step 5: Move processed files to /Done
    moved_files = []
    for filepath in files:
        dest = move_to_done(filepath)
        moved_files.append(dest)

    # Step 6: Log everything
    for s in summaries:
        log_action(f"Processed: {s['filename']} | Title: {s['title']}")
    log_action(f"Plan written: {plan_path}")
    for dest in moved_files:
        log_action(f"Moved to Done: {dest}")

    # Success confirmation
    print("\n" + "=" * 55)
    print("  SUCCESS — Basic File Handler Complete")
    print("=" * 55)
    print(f"\n  Files processed : {len(summaries)}")
    print(f"  Plan written to : {plan_path}")
    print(f"  Files moved to  : {DONE_DIR}")
    for dest in moved_files:
        print(f"    - {dest}")
    print()


if __name__ == "__main__":
    run()
