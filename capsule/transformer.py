"""
Pluggable data transformer for Data Capsule.

Architecture:
    Transformer (ABC)
        └── SimulatedAITransformer  — deterministic, no external calls
        └── LLMTransformer          — TODO: OpenAI / local LLM backed

The transformer receives:
    - raw data (dict)
    - policy (Policy object)

And produces:
    - allowed_view: structured dict of policy-compliant fields
    - redactions: list of fields that were stripped
    - derivations: list of computed field names

Key design constraint:
    The transformer MUST produce structured JSON output, not prose summaries.
    This is enforced by the interface contract and validated by the engine.
"""

from abc import ABC, abstractmethod
from typing import Any

# TODO: Import LLM client when LLMTransformer is implemented
# from openai import OpenAI


class TransformResult:
    """Structured result from a transformer execution."""

    def __init__(
        self,
        allowed_view: dict[str, Any],
        redactions: list[str],
        derivations: list[str],
    ):
        self.allowed_view = allowed_view
        self.redactions = redactions
        self.derivations = derivations

    def to_dict(self) -> dict:
        return {
            "allowed_view": self.allowed_view,
            "redactions": self.redactions,
            "derivations": self.derivations,
        }


class Transformer(ABC):
    """
    Abstract base class for all capsule transformers.

    To implement a new transformer:
        1. Subclass Transformer
        2. Implement transform(raw_data, policy) -> TransformResult
        3. Register it with the CapsuleEngine

    The contract:
        - Output MUST be structured (dict), never free-text
        - Only fields allowed by policy may appear in allowed_view
        - All denied fields MUST appear in redactions
        - Derivations must be listed explicitly
    """

    @abstractmethod
    def transform(self, raw_data: dict, policy: "Policy") -> TransformResult:
        """
        Transform raw data according to policy constraints.

        Args:
            raw_data: The original, unfiltered data record
            policy: The Policy object defining access rules

        Returns:
            TransformResult with allowed_view, redactions, and derivations
        """
        ...

    # TODO: Add validation hook for future attestation support
    # @abstractmethod
    # def attest(self, result: TransformResult) -> AttestationProof:
    #     """Generate cryptographic proof that transformation followed policy."""
    #     ...


class SimulatedAITransformer(Transformer):
    """
    Deterministic transformer that simulates AI-driven data shaping.

    This implementation uses straightforward Python logic to:
        - Strip denied fields
        - Filter nested structures to allowed sub-fields
        - Compute derivations (count, most_recent, distinct)

    It is structured identically to how an LLM-backed transformer would
    work — same inputs, same output format — making it a drop-in
    replacement target for v0.2.

    Why "simulated AI"?
        In production, the transformation logic (especially derivations
        like categorization or summarization) would be handled by an LLM.
        This version uses deterministic rules so the system works without
        external API calls, while maintaining the exact same interface.
    """

    def transform(self, raw_data: dict, policy: "Policy") -> TransformResult:
        allowed_view = {}
        redactions = []
        derivations = []

        # ---------------------------------------------------------
        # Step 1: Apply top-level field filtering
        # ---------------------------------------------------------
        for field_name, field_value in raw_data.items():
            # Deny takes absolute precedence
            if policy.is_field_denied(field_name):
                redactions.append(field_name)
                continue

            # Explicit allow — include directly
            if policy.is_field_allowed(field_name):
                allowed_view[field_name] = field_value
                continue

            # Nested rules — filter sub-fields
            nested_rules = policy.get_nested_rules(field_name)
            if nested_rules is not None:
                allowed_view[field_name] = self._filter_nested(
                    field_value, nested_rules, policy
                )
                continue

            # Default: deny (least privilege)
            redactions.append(field_name)

        # ---------------------------------------------------------
        # Step 2: Compute derivations
        # ---------------------------------------------------------
        for deriv_name, deriv_def in policy.get_allowed_derivations().items():
            result = self._compute_derivation(deriv_name, deriv_def, raw_data)
            if result is not None:
                allowed_view[deriv_name] = result
                derivations.append(deriv_name)

        return TransformResult(
            allowed_view=allowed_view,
            redactions=redactions,
            derivations=derivations,
        )

    def _filter_nested(
        self, data: Any, rules: dict, policy: "Policy"
    ) -> Any:
        """
        Filter a nested structure (list of dicts or single dict)
        according to nested allow/deny rules.
        """
        allowed_subfields = set(rules.get("allow", []))
        denied_subfields = set(rules.get("deny", []))
        max_items = policy.get_constraint("max_tickets_returned", 100)

        if isinstance(data, list):
            filtered = []
            for item in data[:max_items]:
                if isinstance(item, dict):
                    filtered.append(self._filter_dict(item, allowed_subfields, denied_subfields))
                else:
                    filtered.append(item)
            return filtered
        elif isinstance(data, dict):
            return self._filter_dict(data, allowed_subfields, denied_subfields)
        else:
            return data

    @staticmethod
    def _filter_dict(
        record: dict, allowed: set[str], denied: set[str]
    ) -> dict:
        """Keep only allowed fields, exclude denied fields from a dict."""
        result = {}
        for key, value in record.items():
            if key in denied:
                continue
            if allowed and key in allowed:
                result[key] = value
            elif not allowed:
                # If no allow list specified, include everything not denied
                result[key] = value
        return result

    def _compute_derivation(
        self, name: str, definition: dict, raw_data: dict
    ) -> Any:
        """
        Compute a single derivation based on its type.

        Supported derivation types:
            - count: count items matching a filter
            - most_recent: return the most recent item by a sort field
            - distinct: return unique values of a field

        TODO: In v0.2, this method would call an LLM with a constrained
        prompt like: "Given the following records, compute {name} as
        defined by: {definition}. Return ONLY structured JSON."
        """
        source_field = definition.get("source", "")
        source_data = raw_data.get(source_field, [])

        if not isinstance(source_data, list):
            return None

        deriv_type = definition.get("type", "")
        filter_criteria = definition.get("filter", {})

        # Apply filter if specified
        if filter_criteria:
            source_data = [
                item for item in source_data
                if all(item.get(k) == v for k, v in filter_criteria.items())
            ]

        if deriv_type == "count":
            return len(source_data)

        elif deriv_type == "most_recent":
            sort_by = definition.get("sort_by", "created")
            if not source_data:
                return None
            sorted_data = sorted(
                source_data,
                key=lambda x: x.get(sort_by, ""),
                reverse=True,
            )
            # Return metadata only (strip messages per constraint)
            item = sorted_data[0]
            return {
                k: v for k, v in item.items()
                if k != "messages"  # Always strip raw messages from derivations
            }

        elif deriv_type == "distinct":
            field = definition.get("field", "")
            return sorted(set(
                item.get(field) for item in source_data
                if item.get(field) is not None
            ))

        else:
            # Unknown derivation type — skip safely
            # TODO: Log warning for unknown derivation types
            return None


# TODO: Implement LLMTransformer for v0.2
#
# class LLMTransformer(Transformer):
#     """
#     LLM-backed transformer that uses a language model for derivations.
#
#     The LLM is called with:
#         - A constrained system prompt enforcing structured output
#         - The filtered (already-redacted) data as context
#         - The derivation definition as the task
#
#     Key safety properties:
#         - The LLM never sees denied fields (redaction happens BEFORE LLM call)
#         - Output is validated against expected schema
#         - All LLM calls are logged for audit
#
#     TODO: Implement with OpenAI / Anthropic / local model
#     TODO: Add output schema validation (JSON Schema or Pydantic)
#     TODO: Add retry logic with exponential backoff
#     TODO: Add cost tracking per transformation
#     """
#
#     def __init__(self, model: str = "gpt-4o-mini", api_key: str = None):
#         self.model = model
#         self.client = OpenAI(api_key=api_key)
#
#     def transform(self, raw_data: dict, policy: "Policy") -> TransformResult:
#         # Step 1: Redact denied fields BEFORE sending to LLM
#         # Step 2: Call LLM for each derivation with constrained prompt
#         # Step 3: Validate LLM output against expected schema
#         # Step 4: Assemble TransformResult
#         raise NotImplementedError("LLMTransformer coming in v0.2")
