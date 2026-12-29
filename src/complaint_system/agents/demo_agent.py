"""Demonstration-mode supervisor agent for ResolveNexa AI.

Purpose: let the product run end to end with zero model calls — either for
first-time local evaluation or for Streamlit Community Cloud hosting, where a
local LLM cannot run. This mode is always clearly labelled in the UI as
"Demonstration Mode" so it is never confused with the live local-LLM path.

Behavior intentionally mirrors the real agent pair:
- classification with matched criteria and reasoning (rule based),
- severity, category, routing, actions and next steps (rule based),
- the same AgentResponse / ComplaintResponse models,
- the same human approval flow downstream.

This is a deterministic fallback, not a replacement for the Strands agents.
"""

from datetime import datetime

from ..models.agent_response import AgentResponse
from ..models.complaint import Complaint
from ..models.complaint_criteria import ComplaintCriteria
from ..models.complaint_response import ComplaintResponse

CATEGORY_RULES = [
    (["unauthorized", "fraud", "stolen card", "didn't make", "did not make", "identity"],
     "unauthorized_transaction", "fraud_and_security"),
    (["late fee", "hidden fee", "overcharged", "charged twice", "duplicate charge",
      "incorrect charge", "fee dispute", "overdraft"],
     "fee_dispute", "billing_and_fees"),
    (["credit report", "credit score", "credit bureau", "credit limit"],
     "credit_reporting_error", "credit_services"),
    (["claim", "policy", "premium", "coverage", "denied", "reimbursement"],
     "claim_handling_dispute", "disputes"),
    (["outage", "downtime", "sla", "server", "software", "ticket", "escalat",
      "vendor", "delivery"],
     "service_delivery_issue", "disputes"),
    (["account access", "locked out", "login", "closed my account", "closing account",
      "statement", "balance"],
     "account_access_issue", "account_services"),
]

REGULATORY_SIGNALS = [
    "regulator", "consumer protection", "ombudsman", "lawyer", "legal action",
    "complaint with the", "file a complaint", "central bank", "ico", "gdpr",
]

SEVERITY_ORDER = ["low", "medium", "high", "critical"]


def _count_matches(transcript_lower: str, phrases: list[str]) -> list[str]:
    return [p for p in phrases if p in transcript_lower]


class DemoSupervisorAgent:
    """Rule-based stand-in for SupervisorAgent used in demonstration mode."""

    def __init__(self, criteria: ComplaintCriteria):
        self.criteria = criteria

    # --- classification -------------------------------------------------

    def _classify(self, transcript: str) -> tuple[bool, list[str], str, list[str]]:
        text = transcript.lower()
        keyword_hits = _count_matches(text, [k.lower() for k in self.criteria.keywords])
        sentiment_hits = _count_matches(text, [s.lower() for s in self.criteria.sentiment_indicators])
        regulatory_hits = _count_matches(text, REGULATORY_SIGNALS)

        matched = keyword_hits + sentiment_hits
        is_complaint = (len(keyword_hits) >= 1 and len(sentiment_hits) >= 1) or len(keyword_hits) >= 2

        if is_complaint:
            signals = ", ".join(matched[:6]) if matched else "adversarial tone"
            reasoning = (
                "Demonstration Mode: the customer describes a concrete service failure "
                "and expresses clear dissatisfaction. "
                f"Matched criteria: {signals}. "
                "The interaction is classified as a complaint and routed to the "
                "Complaints Agent for severity and routing assessment."
            )
        else:
            reasoning = (
                "Demonstration Mode: the customer asks routine questions in a neutral, "
                "cooperative tone. No complaint criteria matched, so the interaction is "
                "classified as a non-complaint."
            )
        return is_complaint, matched, reasoning, regulatory_hits

    # --- complaint analysis ---------------------------------------------

    def _analyze(self, transcript: str, matched: list[str], regulatory_hits: list[str]) -> ComplaintResponse:
        text = transcript.lower()

        category, routing = "general_complaint", "disputes"
        for phrases, cat, route in CATEGORY_RULES:
            if any(p in text for p in phrases):
                category, routing = cat, route
                break

        score = len(matched) + (2 * len(regulatory_hits))
        thresholds = self.criteria.severity_thresholds or {}
        severity = "low"
        for level in reversed(SEVERITY_ORDER):
            threshold = thresholds.get(level)
            if threshold is not None and score >= int(threshold):
                severity = level
                break

        if severity in ("high", "critical") and regulatory_hits:
            routing = "escalations"

        if severity == "critical":
            actions = [
                "Complaint logged with critical priority",
                "Regulatory risk flag raised",
                "Senior duty manager notified",
            ]
            next_steps = [
                "Contact the customer within 1 business hour",
                "Prepare written resolution summary for compliance review",
            ]
        elif severity == "high":
            actions = [
                "Complaint logged with high priority",
                "Case created and assigned to specialist queue",
            ]
            next_steps = [
                "Follow up with the customer within 24 hours",
                "Escalate if unresolved after first contact",
            ]
        elif severity == "medium":
            actions = [
                "Complaint logged for review",
                "Routing group notified",
            ]
            next_steps = [
                "Follow up with the customer within 48 hours",
            ]
        else:
            actions = ["Complaint logged for review"]
            next_steps = ["Follow up with the customer"]

        return ComplaintResponse(
            severity=severity,
            category=category,
            routing_group=routing,
            actions_taken=actions,
            next_steps=next_steps,
        )

    # --- public API (mirrors SupervisorAgent) ---------------------------

    def process_transcript(self, transcript: str) -> AgentResponse:
        if not transcript or not transcript.strip():
            return AgentResponse(
                is_complaint=False,
                summary="Empty transcript provided - no classification performed",
            )

        is_complaint, matched, reasoning, regulatory_hits = self._classify(transcript)

        if not is_complaint:
            return AgentResponse(
                is_complaint=False,
                summary=f"Non-complaint: {reasoning}",
            )

        complaint_response = self._analyze(transcript, matched, regulatory_hits)
        complaint = Complaint(
            transcript=transcript,
            classification_result="complaint",
            timestamp=datetime.now(),
            matched_criteria=matched,
        )
        summary = (
            "Complaint identified: " + reasoning
            + f" Severity: {complaint_response.severity}, "
            f"Category: {complaint_response.category}."
        )
        return AgentResponse(
            is_complaint=True,
            summary=summary,
            complaint=complaint,
            complaint_response=complaint_response,
        )

    # --- presentation helpers for the demo UI panels ---------------------

    @staticmethod
    def supervisor_text(response: AgentResponse) -> str:
        return response.summary

    @staticmethod
    def complaints_text(response: AgentResponse) -> str:
        cr = response.complaint_response
        if not cr:
            return "*No complaint processing needed*"
        actions = "\n".join(f"- {a}" for a in cr.actions_taken)
        steps = "\n".join(f"- {s}" for s in cr.next_steps)
        return (
            f"**Severity:** {cr.severity.title()}\n\n"
            f"**Category:** {cr.category.replace('_', ' ').title()}\n\n"
            f"**Routing:** {cr.routing_group.replace('_', ' ').title()}\n\n"
            f"**Actions Taken:**\n{actions}\n\n"
            f"**Next Steps:**\n{steps}"
        )
