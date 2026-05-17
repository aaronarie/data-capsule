# 🔒 Data Capsule

**Policy-driven data capsules that transform raw data into least-privilege, policy-approved views for AI applications.**

> AI apps should never see your raw data. They should see exactly what policy allows — nothing more.

---

## The Problem

Every time an AI application touches customer data, you face a choice:

| Traditional Approach | Data Capsule Approach |
|---|---|
| AI reads raw database rows | AI reads a **policy-shaped capsule** |
| PII scattered across prompts & logs | PII **never leaves the boundary** |
| "Trust the model" | **Verify the output** |
| Audit = grep through logs | Audit = **structured evidence per request** |

Most teams either block AI from data entirely (losing value) or hand over everything (creating risk). Data Capsule is the third option: **structured, minimal, auditable access**.

---

## Before vs After

### ❌ Before — Raw data handed to AI

```json
{
  "name": "Maria Chen",
  "email": "maria.chen@example.com",
  "phone": "+1-503-555-0182",
  "address": "2847 NW Thurman St, Portland, OR 97210",
  "ssn_last4": "7291",
  "support_tickets": [
    {
      "id": "TKT-40921",
      "subject": "Billing discrepancy on invoice #8812",
      "status": "open",
      "created": "2026-04-18T09:32:00Z",
      "messages": ["I was charged twice for...", "Agent: Let me look into..."]
    }
  ],
  "internal_notes": "High-value account. Escalate to retention if churn risk detected."
}
```

The AI sees **everything** — name, email, SSN, internal strategy notes.

### ✅ After — Capsule output

```json
{
  "allowed_view": {
    "account_tier": "premium",
    "open_ticket_count": 2,
    "latest_ticket": {
      "id": "TKT-40921",
      "subject": "Billing discrepancy on invoice #8812",
      "status": "open",
      "created": "2026-04-18T09:32:00Z",
      "category": "billing"
    },
    "last_resolution": {
      "id": "TKT-40814",
      "resolved": "2026-04-02T14:20:00Z",
      "resolution_type": "refund_processed"
    }
  },
  "redactions": ["name", "email", "phone", "address", "ssn_last4", "internal_notes"],
  "derivations": ["open_ticket_count", "latest_ticket", "last_resolution", "category"],
  "metadata": {
    "policy_id": "support_agent_v1",
    "execution_time": "2026-05-01T08:00:00Z",
    "validation": "passed"
  }
}
```

The AI gets **exactly** what it needs. Nothing more. Fully traceable.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        DATA CAPSULE                             │
│                                                                 │
│  ┌──────────┐    ┌────────────┐    ┌──────────────┐             │
│  │ Raw Data │──▶│   Policy   │───▶│ Transformer  │             │
│  │ (never   │    │  Engine    │    │ (simulated   │             │
│  │  shared) │    │            │    │  AI / LLM)   │             │
│  └──────────┘    └─────┬──────┘    └──────┬───────┘             │
│                        │                  │                     │
│                        ▼                  ▼                     │
│                 ┌─────────────────────────────┐                 │
│                 │     Capsule Output          │                 │
│                 │  ┌─────────────────────┐    │                 │
│                 │  │ allowed_view        │    │                 │
│                 │  │ redactions[]        │    │                 │
│                 │  │ derivations[]       │    │                 │
│                 │  │ metadata{}          │    │                 │
│                 │  └─────────────────────┘    │                 │
│                 └──────────────┬──────────────┘                 │
│                                │                                │
└────────────────────────────────┼────────────────────────────────┘
                                 │
                                 ▼
                        ┌────────────────┐
                        │   AI App       │
                        │ (reads ONLY    │
                        │  capsule data) │
                        └────────────────┘
```

**Key invariant:** The AI application *never* imports, opens, or references the raw data source. It receives only the capsule output — a structured, redacted, policy-shaped view.

---

## Quick Start

```bash
# Clone
git clone https://github.com/your-org/data-capsule.git
cd data-capsule

# Install (stdlib only — no heavy deps)
pip install -r requirements.txt

# Run the full demo
python scripts/run_demo.py
```

**Total time: ~30 seconds.** No API keys. No containers. No cloud.

---

## What the Demo Does

| Step | Action | Purpose |
|------|--------|---------|
| 1 | Print raw customer record | Show what's at risk |
| 2 | Load policy, run capsule engine | Transform under constraints |
| 3 | Print capsule output | Show what AI actually sees |
| 4 | Run demo AI app on capsule data | Prove the app works without raw data |
| 5 | Print AI-generated support summary | Show useful output from minimal data |

---

## Project Structure

```
data-capsule/
├── README.md
├── requirements.txt
├── capsule/
│   ├── __init__.py          # Package exports
│   ├── policy.py            # Policy loader & field-level access control
│   ├── transformer.py       # Pluggable transformer (simulated AI / future LLM)
│   └── engine.py            # Orchestrator: policy + transform + audit
├── data/
│   └── raw_customer.json    # Realistic sensitive customer record
├── policies/
│   └── support_policy.json  # Support-agent scoped policy
├── output/
│   └── capsule_output.json  # Generated capsule (written by engine)
├── app/
│   └── demo_app.py          # AI app that reads ONLY capsule output
└── scripts/
    └── run_demo.py          # End-to-end demo script
```

---

## Policy Format

Policies are declarative JSON. No code required to define access rules.

```json
{
  "policy_id": "support_agent_v1",
  "description": "Least-privilege view for AI-powered support tools",
  "deny_fields": ["name", "email", "phone", "address", "ssn_last4", "internal_notes"],
  "allow_fields": ["account_tier", "support_tickets"],
  "allowed_ticket_fields": ["id", "subject", "status", "created", "resolution_type"],
  "derivations": {
    "open_ticket_count": "count(support_tickets where status=open)",
    "latest_ticket": "most_recent(support_tickets)",
    "last_resolution": "most_recent(support_tickets where status=resolved)"
  }
}
```

---

## Design Principles

1. **Least privilege by default** — deny everything, allow explicitly
2. **Structured output, not summaries** — capsules are JSON, not prose
3. **Auditable** — every capsule includes what was removed, what was derived, and under which policy
4. **Pluggable transformer** — swap deterministic logic for an LLM when ready
5. **No magic** — readable Python, no frameworks, no hidden behavior

---

## Roadmap

| Phase | Feature | Status |
|-------|---------|--------|
| v0.1 | Core engine + policy + simulated transformer | ✅ Current |
| v0.2 | LLM-backed transformer (OpenAI / local) | 🔜 Planned |
| v0.3 | Capsule Registry — versioned capsule definitions | 📋 Design |
| v0.4 | Capsule Runtime — sandboxed execution environment | 📋 Design |
| v0.5 | Attestation — cryptographic proof of policy compliance | 📋 Design |
| v0.6 | Multi-source capsules (join across DB + API + file) | 📋 Design |
| v1.0 | Production-ready SDK with CLI | 🎯 Target |

---

## Contributing

This is an early-stage project. If you care about AI security, data minimization, or policy-as-code — open an issue or PR.

---

## License

Apache 2.0
