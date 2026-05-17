"""
Demo AI Application — reads ONLY capsule output.

This simulates an AI-powered support tool that generates a customer
support briefing. Critically, this app:

    ✅ Reads from capsule output (policy-shaped, minimal data)
    ❌ Does NOT import, open, or reference raw customer data
    ❌ Does NOT access PII (name, email, phone, address)
    ❌ Does NOT see internal business notes

The app demonstrates that useful AI features can be built on
least-privilege data. You don't need to hand over everything.
"""

import json
import sys
from datetime import datetime, timezone


# ─────────────────────────────────────────────────────────
# IMPORTANT: This app imports NOTHING from capsule internals.
# It reads a JSON file. That's it. This is the trust boundary.
# ─────────────────────────────────────────────────────────


def load_capsule(capsule_path: str) -> dict:
    """Load the capsule output file. This is the ONLY data source."""
    with open(capsule_path, "r") as f:
        return json.load(f)


def generate_support_briefing(capsule: dict) -> dict:
    """
    Generate a structured support briefing from capsule data.

    This simulates what an LLM-powered support tool would produce.
    In production, this function would call an LLM with the capsule
    data as context. For the demo, we use deterministic logic.

    TODO: Replace with LLM call in v0.2
        prompt = f"Given this customer context: {json.dumps(view)}, "
                 f"generate a support briefing as structured JSON."
    """
    view = capsule.get("allowed_view", {})
    metadata = capsule.get("metadata", {})

    # --- Extract capsule fields ---
    account_tier = view.get("account_tier", "unknown")
    open_count = view.get("open_ticket_count", 0)
    latest = view.get("latest_ticket", {})
    last_resolved = view.get("last_resolution", {})
    categories = view.get("ticket_categories", [])

    # --- Determine urgency ---
    if open_count >= 3:
        urgency = "critical"
    elif open_count >= 2:
        urgency = "high"
    elif open_count >= 1:
        urgency = "medium"
    else:
        urgency = "low"

    # Boost urgency for premium accounts with open tickets
    if account_tier == "premium" and open_count > 0:
        urgency_levels = ["low", "medium", "high", "critical"]
        idx = min(urgency_levels.index(urgency) + 1, 3)
        urgency = urgency_levels[idx]

    # --- Build recommended actions ---
    actions = []

    if latest.get("status") == "open":
        actions.append({
            "action": "prioritize_ticket",
            "ticket_id": latest.get("id"),
            "reason": f"Most recent ticket is open (priority: {latest.get('priority', 'unknown')})"
        })

    if "billing" in categories:
        actions.append({
            "action": "review_billing",
            "reason": "Customer has billing-related tickets — check for patterns"
        })

    if last_resolved and last_resolved.get("resolution_type") == "refund_processed":
        actions.append({
            "action": "verify_refund_satisfaction",
            "ticket_id": last_resolved.get("id"),
            "reason": "Recent refund was processed — confirm customer received it"
        })

    if open_count > 1:
        actions.append({
            "action": "consolidate_tickets",
            "reason": f"{open_count} open tickets may be related — consider merging"
        })

    # --- Assemble briefing ---
    briefing = {
        "briefing_type": "customer_support_summary",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_source": "capsule",
        "policy_id": metadata.get("policy_id", "unknown"),
        "summary": {
            "account_tier": account_tier,
            "open_tickets": open_count,
            "urgency": urgency,
            "active_categories": categories,
            "latest_ticket_id": latest.get("id"),
            "latest_ticket_subject": latest.get("subject"),
            "last_resolution_type": last_resolved.get("resolution_type") if last_resolved else None,
        },
        "recommended_actions": actions,
        "data_assurance": {
            "pii_exposure": "none",
            "fields_available": list(view.keys()),
            "redacted_fields": capsule.get("redactions", []),
            "capsule_validation": metadata.get("validation", "unknown"),
        },
    }

    return briefing


def main(capsule_path: str = "output/capsule_output.json") -> dict:
    """Run the demo AI app."""
    capsule = load_capsule(capsule_path)
    briefing = generate_support_briefing(capsule)
    return briefing


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "output/capsule_output.json"
    result = main(path)
    print(json.dumps(result, indent=2))
