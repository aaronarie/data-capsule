"""
Data Capsule — Policy-driven data views for AI applications.

Core exports:
    - Policy: loads and validates policy definitions
    - Transformer: pluggable data transformer (simulated AI / future LLM)
    - CapsuleEngine: orchestrates policy + transformation + audit trail
"""

from capsule.policy import Policy
from capsule.transformer import Transformer, SimulatedAITransformer
from capsule.engine import CapsuleEngine

__version__ = "0.1.0"
__all__ = ["Policy", "Transformer", "SimulatedAITransformer", "CapsuleEngine"]
