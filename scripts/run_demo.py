#!/usr/bin/env python3
"""
Data Capsule — End-to-End Demo

This script demonstrates the full capsule pipeline:

    Step 1: Show raw data (the risk)
    Step 2: Run capsule transformation (policy + engine)
    Step 3: Show capsule output (what AI actually sees)
    Step 4: Run AI app on capsule data (prove it works)
    Step 5: Show final result (useful output from minimal data)

Run:
    python scripts/run_demo.py
"""

import json
import logging
import os
import sys

# ─────────────────────────────────────────────────────────
# Path setup — ensure imports work from project root
# ─────────────────────────────────────────────────────────
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from capsule.policy import Policy
from capsule.transformer import SimulatedAITransformer
from capsule.engine import CapsuleEngine

# Also import the demo app — note it only reads capsule output
sys.path.insert(0, os.path.join(PROJECT_ROOT, "app"))
from demo_app import generate_support_briefing


# ─────────────────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────────────────
RAW_DATA_PATH = os.path.join(PROJECT_ROOT, "data", "raw_customer.json")
POLICY_PATH = os.path.join(PROJECT_ROOT, "policies", "support_policy.json")
OUTPUT_PATH = os.path.join(PROJECT_ROOT, "output", "capsule_output.json")


# ─────────────────────────────────────────────────────────
# Formatting helpers
# ─────────────────────────────────────────────────────────
BOLD = "\033[1m"
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
DIM = "\033[2m"
RESET = "\033[0m"

DIVIDER = f"{DIM}{'─' * 70}{RESET}"


def banner(step: int, title: str, color: str = CYAN) -> None:
    print(f"\n{DIVIDER}")
    print(f"{color}{BOLD}  STEP {step}: {title}{RESET}")
    print(f"{DIVIDER}\n")


def print_json(data: dict, max_lines: int = 50) -> None:
    """Pretty-print JSON with optional truncation."""
    formatted = json.dumps(data, indent=2, default=str)
    lines = formatted.split("\n")
    if len(lines) > max_lines:
        for line in lines[:max_lines]:
            print(f"  {line}")
        print(f"  {DIM}... ({len(lines) - max_lines} more lines){RESET}")
    else:
        for line in lines:
            print(f"  {line}")


def main():
    # Configure logging — show engine audit logs
    logging.basicConfig(
        level=logging.INFO,
        format=f"  {DIM}%(name)s | %(message)s{RESET}",
    )

    print(f"\n{BOLD}{'=' * 70}{RESET}")
    print(f"{BOLD}  🔒 DATA CAPSULE — End-to-End Demo{RESET}")
    print(f"{BOLD}{'=' * 70}{RESET}")
    print(f"\n  Demonstrating policy-driven data transformation for AI applications.")
    print(f"  No PII leakage. Structured output. Full audit trail.\n")

    # =========================================================
    # STEP 1: Show raw data (the risk)
    # =========================================================
    banner(1, "RAW DATA — What's at risk", RED)

    raw_data = CapsuleEngine.load_raw_data(RAW_DATA_PATH)

    print(f"  {RED}{BOLD}⚠ This is what an unprotected AI app would see:{RESET}\n")
    print_json(raw_data)

    # Highlight sensitive fields
    sensitive = ["name", "email", "phone", "address", "ssn_last4",
                 "payment_method", "internal_notes"]
    print(f"\n  {RED}{BOLD}Sensitive fields exposed:{RESET}")
    for field in sensitive:
        if field in raw_data:
            value = raw_data[field]
            if isinstance(value, dict):
                preview = json.dumps(value)[:60] + "..."
            elif isinstance(value, str) and len(value) > 60:
                preview = value[:60] + "..."
            else:
                preview = str(value)
            print(f"    {RED}✗{RESET} {field}: {DIM}{preview}{RESET}")

    # =========================================================
    # STEP 2: Run capsule transformation
    # =========================================================
    banner(2, "CAPSULE TRANSFORMATION — Applying policy", YELLOW)

    # Load and display policy
    policy = Policy(POLICY_PATH)
    print(f"  Policy: {BOLD}{policy.policy_id}{RESET} (v{policy.version})")
    print(f"  {DIM}{policy.description}{RESET}\n")
    print(f"  Denied fields:  {RED}{', '.join(policy.deny_fields)}{RESET}")
    print(f"  Allowed fields: {GREEN}{', '.join(policy.allow_fields)}{RESET}")
    print(f"  Derivations:    {CYAN}{', '.join(policy.derivations.keys())}{RESET}")
    print()

    # Run engine
    transformer = SimulatedAITransformer()
    engine = CapsuleEngine(
        policy_path=POLICY_PATH,
        transformer=transformer,
    )

    print(f"  Running {type(transformer).__name__}...")
    capsule = engine.run(raw_data)

    # Write output
    engine.write_output(capsule, OUTPUT_PATH)
    print(f"\n  {GREEN}{BOLD}✓ Capsule generated and written to: {OUTPUT_PATH}{RESET}")

    # =========================================================
    # STEP 3: Show capsule output
    # =========================================================
    banner(3, "CAPSULE OUTPUT — What the AI app sees", GREEN)

    print(f"  {GREEN}{BOLD}✓ This is the ONLY data the AI app receives:{RESET}\n")
    print_json(capsule)

    # Summarize what happened
    print(f"\n  {BOLD}Transformation summary:{RESET}")
    print(f"    Fields redacted:  {RED}{len(capsule['redactions'])}{RESET} — {', '.join(capsule['redactions'])}")
    print(f"    Fields derived:   {CYAN}{len(capsule['derivations'])}{RESET} — {', '.join(capsule['derivations'])}")
    print(f"    Validation:       {GREEN}{capsule['metadata']['validation']}{RESET}")

    # =========================================================
    # STEP 4: Run AI app on capsule data
    # =========================================================
    banner(4, "AI APPLICATION — Using capsule data only", CYAN)

    print(f"  The demo app reads {BOLD}only{RESET} from: {OUTPUT_PATH}")
    print(f"  It has {RED}no access{RESET} to raw_customer.json\n")

    briefing = generate_support_briefing(capsule)

    print(f"  {GREEN}{BOLD}✓ Support briefing generated successfully{RESET}\n")

    # =========================================================
    # STEP 5: Show final result
    # =========================================================
    banner(5, "FINAL RESULT — AI output from minimal data", GREEN)

    print_json(briefing)

    # =========================================================
    # Summary
    # =========================================================
    print(f"\n{DIVIDER}")
    print(f"{GREEN}{BOLD}  ✓ DEMO COMPLETE{RESET}")
    print(f"{DIVIDER}\n")

    print(f"  {BOLD}What just happened:{RESET}")
    print(f"    1. Raw data contained {RED}7 sensitive fields{RESET} (PII, payment, internal notes)")
    print(f"    2. Policy {BOLD}{policy.policy_id}{RESET} denied all of them")
    print(f"    3. Transformer produced {CYAN}{len(capsule['derivations'])} derived fields{RESET} from allowed data")
    print(f"    4. Engine validated output — {GREEN}no policy violations{RESET}")
    print(f"    5. AI app generated a useful briefing with {GREEN}zero PII exposure{RESET}")
    print()
    print(f"  {BOLD}The AI app never saw:{RESET}")
    for field in capsule["redactions"]:
        print(f"    {RED}✗{RESET} {field}")
    print()
    print(f"  {BOLD}The AI app produced:{RESET}")
    print(f"    {GREEN}✓{RESET} Urgency assessment: {BOLD}{briefing['summary']['urgency']}{RESET}")
    print(f"    {GREEN}✓{RESET} {len(briefing['recommended_actions'])} recommended actions")
    print(f"    {GREEN}✓{RESET} Data assurance: PII exposure = {GREEN}none{RESET}")
    print()


if __name__ == "__main__":
    main()
