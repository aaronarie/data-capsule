"""
Policy loader and field-level access control.

A Policy defines:
    - which fields are explicitly denied (PII, secrets, internal data)
    - which fields are explicitly allowed
    - nested field rules for complex structures (e.g., ticket sub-fields)
    - allowed derivations (computed fields the transformer may produce)
    - constraints (limits, stripping rules)

Design: deny-first. If a field is not in allow_fields or allow_nested,
it is stripped from the output. deny_fields is an explicit blocklist
that takes precedence over everything.
"""

import json
from typing import Any


class Policy:
    """Immutable policy object loaded from a JSON definition."""

    def __init__(self, policy_path: str):
        with open(policy_path, "r") as f:
            self._raw = json.load(f)

        # --- Core identity ---
        self.policy_id: str = self._raw["policy_id"]
        self.version: str = self._raw.get("version", "0.0.0")
        self.description: str = self._raw.get("description", "")

        # --- Field rules ---
        self.deny_fields: list[str] = self._raw.get("deny_fields", [])
        self.allow_fields: list[str] = self._raw.get("allow_fields", [])
        self.allow_nested: dict = self._raw.get("allow_nested", {})

        # --- Derivations ---
        self.derivations: dict = self._raw.get("derivations", {})

        # --- Constraints ---
        self.constraints: dict = self._raw.get("constraints", {})

    def is_field_denied(self, field_name: str) -> bool:
        """Check if a top-level field is explicitly denied."""
        return field_name in self.deny_fields

    def is_field_allowed(self, field_name: str) -> bool:
        """Check if a top-level field is explicitly allowed."""
        return field_name in self.allow_fields

    def get_nested_rules(self, field_name: str) -> dict | None:
        """Get nested allow/deny rules for a complex field (e.g., support_tickets)."""
        return self.allow_nested.get(field_name)

    def get_allowed_derivations(self) -> dict:
        """Return the derivation definitions this policy permits."""
        return self.derivations

    def get_constraint(self, key: str, default: Any = None) -> Any:
        """Look up a specific constraint value."""
        return self.constraints.get(key, default)

    def validate(self) -> list[str]:
        """
        Run basic validation checks on the policy definition.
        Returns a list of warnings (empty = valid).
        """
        warnings = []

        if not self.policy_id:
            warnings.append("policy_id is missing")

        # Check for overlap between allow and deny
        overlap = set(self.allow_fields) & set(self.deny_fields)
        if overlap:
            warnings.append(
                f"Fields appear in both allow and deny lists: {overlap}"
            )

        # Check derivation sources reference known nested fields
        for deriv_name, deriv_def in self.derivations.items():
            source = deriv_def.get("source", "")
            if source and source not in self.allow_nested and source not in self.allow_fields:
                warnings.append(
                    f"Derivation \'{deriv_name}\' references source \'{source}\' "
                    f"which is not in allow_fields or allow_nested"
                )

        return warnings

    def __repr__(self) -> str:
        return (
            f"Policy(id={self.policy_id!r}, version={self.version!r}, "
            f"deny={len(self.deny_fields)}, allow={len(self.allow_fields)}, "
            f"derivations={len(self.derivations)})"
        )
