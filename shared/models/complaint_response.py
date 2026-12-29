from dataclasses import dataclass, field
from typing import List

from .base import Serializable


# Deterministic category-to-routing mapping shared by every construction path
# (complaints agent parser, supervisor tool-result extraction, MCP parsing).
# Small models occasionally return generic "disputes" routing even when the
# category maps to a specialist queue under the agents' own guidelines.
CATEGORY_ROUTING = {
    "fraud_claim": "fraud_and_security",
    "unauthorized_transaction": "fraud_and_security",
    "identity_theft": "fraud_and_security",
    "account_takeover": "fraud_and_security",
    "credit_reporting_error": "credit_services",
    "credit_limit_dispute": "credit_services",
    "loan_servicing_problem": "credit_services",
    "interest_rate_dispute": "credit_services",
    "account_access_issue": "account_services",
    "account_closure": "account_services",
    "statement_error": "account_services",
    "wrong_balance": "account_services",
    "fee_dispute": "billing_and_fees",
    "overcharge": "billing_and_fees",
    "late_fee": "billing_and_fees",
    "hidden_fee": "billing_and_fees",
    "incorrect_charge": "billing_and_fees",
}


def normalize_routing(category, routing_group) -> str:
    """Return the canonical routing group for a complaint category."""
    normalized = str(routing_group or "disputes").strip().lower() or "disputes"
    category_key = str(category or "").strip().lower()
    if category_key in CATEGORY_ROUTING:
        return CATEGORY_ROUTING[category_key]
    return normalized


@dataclass
class ComplaintResponse(Serializable):
    """Response from the Complaints Agent.

    Attributes:
        severity: "low", "medium", "high", or "critical"
        category: Type of complaint
        routing_group: The team or queue this complaint should be routed to
        actions_taken: Actions performed
        next_steps: Recommended follow-up actions
    """
    severity: str
    category: str
    routing_group: str = "disputes"
    actions_taken: List[str] = field(default_factory=list)
    next_steps: List[str] = field(default_factory=list)
