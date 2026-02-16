"""
=============================================================
  SKILL 2: Task Analyzer
  AI Employee Project - Bronze Tier
=============================================================
  Trigger:  @Task Analyzer
  Purpose:  Analyze files in /Needs_Action, identify type,
            create action plans, check for approval needs,
            and route sensitive items to /Pending_Approval.
  Feature:  Ralph Wiggum Loop for multi-step tasks.
=============================================================
"""

import os
import glob
from datetime import datetime

# ── Paths ───────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEEDS_ACTION = os.path.join(BASE_DIR, "Needs_Action")
PLANS_DIR = os.path.join(BASE_DIR, "Plans")
PENDING_APPROVAL = os.path.join(BASE_DIR, "Pending_Approval")
LOGS_DIR = os.path.join(BASE_DIR, "Logs")
HANDBOOK = os.path.join(BASE_DIR, "Company_Handbook.md")

# ── Sensitivity Keywords ────────────────────────────────────
PAYMENT_KEYWORDS = ["payment", "invoice", "transfer", "wire", "billing", "$"]
SENSITIVE_KEYWORDS = ["password", "ssn", "social security", "credit card",
                      "bank account", "confidential", "secret", "private key",
                      "api key", "token"]
APPROVAL_THRESHOLD = 500  # Flag payments above this amount


# ── Load Handbook ───────────────────────────────────────────
def load_handbook_rules():
    """Load rules from Company_Handbook.md."""
    rules = []
    if os.path.exists(HANDBOOK):
        with open(HANDBOOK, "r", encoding="utf-8") as f:
            for line in f:
                stripped = line.strip()
                if stripped.startswith("- "):
                    rules.append(stripped[2:])
    return rules


# ── Step 1: Analyze Files ──────────────────────────────────
def analyze_file(filepath):
    """Analyze a single file and return its classification."""
    filename = os.path.basename(filepath)

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    content_lower = content.lower()
    lines = [l.strip() for l in content.strip().splitlines() if l.strip()]
    title = lines[0].replace("# ", "") if lines else "Untitled"

    analysis = {
        "filename": filename,
        "filepath": filepath,
        "title": title,
        "content": content,
        "line_count": len(lines),
        "task_type": "file_drop",       # default
        "is_payment": False,
        "is_sensitive": False,
        "needs_approval": False,
        "approval_reasons": [],
        "steps": [],
    }

    # ── Identify Task Type ──────────────────────────────────
    if any(kw in content_lower for kw in PAYMENT_KEYWORDS):
        analysis["task_type"] = "payment_request"
        analysis["is_payment"] = True
    elif any(kw in content_lower for kw in ["meeting", "schedule", "agenda"]):
        analysis["task_type"] = "scheduling"
    elif any(kw in content_lower for kw in ["report", "summary", "review"]):
        analysis["task_type"] = "report"
    elif any(kw in content_lower for kw in ["question", "help", "request", "inquiry"]):
        analysis["task_type"] = "inquiry"
    else:
        analysis["task_type"] = "file_drop"

    # ── Check for Sensitive Content ─────────────────────────
    for kw in SENSITIVE_KEYWORDS:
        if kw in content_lower:
            analysis["is_sensitive"] = True
            analysis["needs_approval"] = True
            analysis["approval_reasons"].append(f"Sensitive data detected: '{kw}'")

    # ── Check Payment Threshold ─────────────────────────────
    if analysis["is_payment"]:
        import re
        amounts = re.findall(r"\$\s?([\d,]+(?:\.\d{2})?)", content)
        for raw_amount in amounts:
            try:
                amount = float(raw_amount.replace(",", ""))
                if amount > APPROVAL_THRESHOLD:
                    analysis["needs_approval"] = True
                    analysis["approval_reasons"].append(
                        f"Payment ${amount:,.2f} exceeds ${APPROVAL_THRESHOLD} threshold"
                    )
            except ValueError:
                pass

    # ── Build Step List ─────────────────────────────────────
    analysis["steps"].append(f"Read and classify: {filename}")
    analysis["steps"].append(f"Type identified: {analysis['task_type']}")

    if analysis["needs_approval"]:
        analysis["steps"].append("Route to /Pending_Approval for review")
    else:
        analysis["steps"].append("Process task normally")

    analysis["steps"].append("Update Plan.md with action items")
    analysis["steps"].append("Log result")

    return analysis


# ── Step 2: Ralph Wiggum Loop ──────────────────────────────
def ralph_wiggum_loop(analyses):
    """
    Ralph Wiggum Loop — iterative multi-step task processor.

    Named for the 'I'm in danger' meme, this loop cycles through
    each analysis step-by-step, checking at every iteration whether
    the task is complete, needs approval, or requires another pass.

    Loop logic:
      1. Pick next unprocessed analysis
      2. Walk through its steps sequentially
      3. If approval needed -> route to /Pending_Approval
      4. If all steps done   -> mark complete
      5. Repeat until queue is empty
    """
    print("\n[RALPH WIGGUM LOOP] Starting multi-step processing...")
    print("─" * 50)

    results = []

    for i, analysis in enumerate(analyses, 1):
        print(f"\n  Loop iteration {i}/{len(analyses)}: {analysis['filename']}")
        print(f"  Task type: {analysis['task_type']}")

        step_count = len(analysis["steps"])
        for step_idx, step in enumerate(analysis["steps"], 1):
            print(f"    Step {step_idx}/{step_count}: {step}")

        # Route decision
        if analysis["needs_approval"]:
            route = "PENDING_APPROVAL"
            route_to_pending_approval(analysis)
        else:
            route = "PROCESSED"

        results.append({
            "filename": analysis["filename"],
            "task_type": analysis["task_type"],
            "route": route,
            "steps_completed": step_count,
        })

        print(f"  Result: {route}")

    print("\n" + "─" * 50)
    print(f"[RALPH WIGGUM LOOP] Complete — {len(results)} task(s) processed.")
    return results


# ── Route to Pending Approval ──────────────────────────────
def route_to_pending_approval(analysis):
    """Copy file content + reasons to /Pending_Approval."""
    os.makedirs(PENDING_APPROVAL, exist_ok=True)
    name, ext = os.path.splitext(analysis["filename"])
    dest_path = os.path.join(PENDING_APPROVAL, f"{name}_REVIEW{ext}")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(dest_path, "w", encoding="utf-8") as f:
        f.write(f"# Pending Approval: {analysis['title']}\n\n")
        f.write(f"**Source:** {analysis['filepath']}\n")
        f.write(f"**Flagged:** {timestamp}\n")
        f.write(f"**Type:** {analysis['task_type']}\n\n")
        f.write("## Reasons for Approval\n\n")
        for reason in analysis["approval_reasons"]:
            f.write(f"- {reason}\n")
        f.write(f"\n## Original Content\n\n")
        f.write(analysis["content"])

    print(f"    [ROUTED] --> {dest_path}")


# ── Step 3: Write Plan.md ──────────────────────────────────
def write_analysis_plan(analyses, results):
    """Create Plan.md in /Plans with the full action plan."""
    os.makedirs(PLANS_DIR, exist_ok=True)
    plan_path = os.path.join(PLANS_DIR, "Plan.md")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(plan_path, "w", encoding="utf-8") as f:
        f.write("# Task Analysis Plan\n\n")
        f.write(f"Generated: {timestamp}\n\n")

        # Summary table
        f.write("## Analysis Summary\n\n")
        f.write("| File | Type | Approval? | Route |\n")
        f.write("|------|------|-----------|-------|\n")
        for a, r in zip(analyses, results):
            approval = "YES" if a["needs_approval"] else "No"
            f.write(f"| {a['filename']} | {a['task_type']} | {approval} | {r['route']} |\n")
        f.write("\n")

        # Detailed steps per file
        f.write("## Action Items\n\n")
        for a in analyses:
            f.write(f"### {a['filename']}\n\n")
            f.write(f"**Type:** {a['task_type']}\n\n")

            if a["needs_approval"]:
                f.write("**APPROVAL REQUIRED:**\n")
                for reason in a["approval_reasons"]:
                    f.write(f"- {reason}\n")
                f.write("\n")

            for step in a["steps"]:
                f.write(f"- [ ] {step}\n")
            f.write("\n")

    print(f"\n[PLAN] Written to: {plan_path}")
    return plan_path


# ── Step 4: Log ────────────────────────────────────────────
def log_action(message):
    """Append entry to activity log."""
    os.makedirs(LOGS_DIR, exist_ok=True)
    log_path = os.path.join(LOGS_DIR, "activity.log")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\n")


# ── Main Entry Point ───────────────────────────────────────
def run():
    """Main analyzer — scans /Needs_Action and processes all files."""
    print("=" * 55)
    print("  @Task Analyzer — Starting")
    print("=" * 55)

    # Load handbook rules
    rules = load_handbook_rules()
    print("\n[HANDBOOK] Rules active:")
    for rule in rules:
        print(f"  - {rule}")

    # Find files
    pattern = os.path.join(NEEDS_ACTION, "*.md")
    files = sorted(glob.glob(pattern))

    if not files:
        print("\n[INFO] No files found in /Needs_Action. Nothing to analyze.")
        log_action("Task Analyzer ran — no files to analyze.")
        return

    print(f"\n[FOUND] {len(files)} file(s) in /Needs_Action\n")

    # Step 1: Analyze each file
    analyses = []
    for filepath in files:
        analysis = analyze_file(filepath)
        analyses.append(analysis)

        print(f"  [{analysis['task_type'].upper()}] {analysis['filename']}")
        if analysis["needs_approval"]:
            for reason in analysis["approval_reasons"]:
                print(f"    !! {reason}")

    # Step 2: Ralph Wiggum Loop for multi-step processing
    results = ralph_wiggum_loop(analyses)

    # Step 3: Write Plan.md
    plan_path = write_analysis_plan(analyses, results)

    # Step 4: Log everything
    for a, r in zip(analyses, results):
        log_action(f"Analyzed: {a['filename']} | Type: {a['task_type']} | Route: {r['route']}")
    log_action(f"Analysis plan written: {plan_path}")

    # Success confirmation
    print("\n" + "=" * 55)
    print("  SUCCESS — Task Analyzer Complete")
    print("=" * 55)
    approval_count = sum(1 for a in analyses if a["needs_approval"])
    print(f"\n  Files analyzed     : {len(analyses)}")
    print(f"  Needing approval   : {approval_count}")
    print(f"  Plan written to    : {plan_path}")
    if approval_count > 0:
        print(f"  Approval queue     : {PENDING_APPROVAL}")
    print()


if __name__ == "__main__":
    run()
