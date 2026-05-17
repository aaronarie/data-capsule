"""
Capsule Engine — the orchestrator.

Responsibilities:
    1. Load and validate the policy
    2. Load raw data
    3. Run the transformer under policy constraints
    4. Validate the output (no denied fields leaked)
    5. Attach audit metadata
    6. Write the capsule output

The engine is the trust boundary. Even if a transformer has a bug,
the engine performs a final validation pass to catch policy violations.
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from capsule.policy import Policy
from capsule.transformer import Transformer, TransformResult

# Configure logging for audit trail
logger = logging.getLogger("capsule.engine")


class CapsuleEngine:
    """
    Main engine that produces policy-compliant capsule outputs.

    Usage:
        engine = CapsuleEngine(
            policy_path="policies/support_policy.json",
            transformer=SimulatedAITransformer(),
        )
        capsule = engine.run(raw_data)
        engine.write_output(capsule, "output/capsule_output.json")
    """

    def __init__(self, policy_path: str, transformer: Transformer):
        self.policy = Policy(policy_path)
        self.transformer = transformer

        # Validate policy on load
        warnings = self.policy.validate()
        if warnings:
            for w in warnings:
                logger.warning(f"Policy validation warning: {w}")

    def run(self, raw_data: dict) -> dict:
        """
        Execute the full capsule transformation pipeline.

        Args:
            raw_data: The original data record (dict)

        Returns:
            Complete capsule output dict with allowed_view, redactions,
            derivations, and metadata.
        """
        start_time = datetime.now(timezone.utc)

        # --- Step 1: Run transformer ---
        logger.info(f"Running transformer: {type(self.transformer).__name__}")
        result: TransformResult = self.transformer.transform(
            raw_data, self.policy
        )

        # --- Step 2: Post-transformation validation ---
        # Safety net: verify no denied fields leaked through the transformer
        validation_status = self._validate_output(result)

        # --- Step 3: Build audit metadata ---
        end_time = datetime.now(timezone.utc)
        execution_ms = (end_time - start_time).total_seconds() * 1000

        metadata = {
            "policy_id": self.policy.policy_id,
            "policy_version": self.policy.version,
            "transformer": type(self.transformer).__name__,
            "execution_time": end_time.isoformat(),
            "execution_duration_ms": round(execution_ms, 2),
            "validation": validation_status,
            # TODO: Add capsule hash for integrity verification
            # "capsule_hash": hashlib.sha256(json.dumps(result.allowed_view).encode()).hexdigest(),
            # TODO: Add attestation signature
            # "attestation": self.transformer.attest(result),
        }

        # --- Step 4: Assemble capsule output ---
        capsule_output = {
            "allowed_view": result.allowed_view,
            "redactions": result.redactions,
            "derivations": result.derivations,
            "metadata": metadata,
        }

        # --- Step 5: Log audit trail ---
        self._log_audit(result, metadata)

        return capsule_output

    def _validate_output(self, result: TransformResult) -> str:
        """
        Post-transformation validation: ensure no denied fields leaked.

        This is the engine's safety net. Even if a transformer implementation
        has a bug, this check catches policy violations before the capsule
        is written.

        Returns:
            "passed" if validation succeeds, "failed:<reason>" otherwise
        """
        leaked_fields = []

        for denied_field in self.policy.deny_fields:
            if denied_field in result.allowed_view:
                leaked_fields.append(denied_field)
                # Remove the leaked field immediately
                del result.allowed_view[denied_field]
                # Add it to redactions if not already there
                if denied_field not in result.redactions:
                    result.redactions.append(denied_field)

        if leaked_fields:
            logger.error(
                f"POLICY VIOLATION: Transformer leaked denied fields: "
                f"{leaked_fields}. Fields have been removed by engine."
            )
            return f"failed:leaked_fields:{','.join(leaked_fields)}"

        # Verify structured output constraint
        if self.policy.get_constraint("require_structured_output", False):
            if not isinstance(result.allowed_view, dict):
                logger.error("POLICY VIOLATION: Output is not structured (dict)")
                return "failed:output_not_structured"

        return "passed"

    def _log_audit(self, result: TransformResult, metadata: dict) -> None:
        """Log a structured audit entry for this transformation."""
        logger.info(
            f"Capsule generated | "
            f"policy={metadata['policy_id']} | "
            f"redacted={len(result.redactions)} fields | "
            f"derived={len(result.derivations)} fields | "
            f"allowed={len(result.allowed_view)} fields | "
            f"validation={metadata['validation']} | "
            f"duration={metadata['execution_duration_ms']}ms"
        )

        # Detailed field-level logging
        logger.debug(f"  Redacted fields: {result.redactions}")
        logger.debug(f"  Derived fields: {result.derivations}")
        logger.debug(f"  Allowed fields: {list(result.allowed_view.keys())}")

    @staticmethod
    def load_raw_data(data_path: str) -> dict:
        """Load raw data from a JSON file."""
        with open(data_path, "r") as f:
            return json.load(f)

    @staticmethod
    def write_output(capsule: dict, output_path: str) -> None:
        """Write capsule output to a JSON file."""
        # Ensure output directory exists
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w") as f:
            json.dump(capsule, f, indent=2, default=str)

        logger.info(f"Capsule written to: {output_path}")

    # TODO: Add method for capsule registry integration
    # def register_capsule(self, capsule: dict, registry_url: str) -> str:
    #     """Register this capsule output with a central registry."""
    #     ...

    # TODO: Add sandbox runtime support
    # def run_sandboxed(self, raw_data: dict) -> dict:
    #     """Run transformation in an isolated sandbox environment."""
    #     # Use subprocess / container / WASM to isolate transformer execution
    #     # This prevents a malicious transformer from exfiltrating data
    #     ...
