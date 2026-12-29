"""Synthetic sample library for ResolveNexa AI demonstrations.

Every transcript below is fully fictional and exists only to exercise the
agents. No real customer data is used anywhere in this product.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class SampleCase:
    sample_id: str
    industry: str
    title: str
    is_complaint: bool
    transcript: str
    expected_highlights: List[str] = field(default_factory=list)


SAMPLE_CASES: List[SampleCase] = [
    SampleCase(
        sample_id="bank-late-fee",
        industry="Banking",
        title="Disputed late fee on an on-time payment",
        is_complaint=True,
        transcript=(
            "Agent: Thank you for calling ResolveBank customer service. My name is David. How can I help you today?\n\n"
            "Customer: Hi David. I'm calling about a late fee that was charged to my credit card account. "
            "I made my payment on time but it still shows a $39 late fee.\n\n"
            "Agent: I'm sorry to hear about that. Let me take a look at your account.\n\n"
            "Customer: I submitted the payment two days before the due date and I have the confirmation email to prove it. "
            "Your system delayed processing it and now I'm being penalized. This has happened before and I'm fed up.\n\n"
            "Agent: I understand your concern. Let me see what options are available.\n\n"
            "Customer: I've been a loyal customer for eight years and I always pay on time. "
            "If this isn't resolved today I'm going to file a complaint with the consumer protection bureau "
            "and close all my accounts with your bank. I also want written confirmation that this fee is being reversed."
        ),
        expected_highlights=["Billing & Fees routing", "Severity: medium/high", "Regulatory escalation signal"],
    ),
    SampleCase(
        sample_id="bank-unauthorized-charge",
        industry="Banking",
        title="Unauthorized card charge reported as fraud",
        is_complaint=True,
        transcript=(
            "Agent: Thank you for calling ResolveBank fraud support. How can I help?\n\n"
            "Customer: I just checked my statement and there is a charge of $612 from a merchant I have never heard of. "
            "I did not make this purchase. My card is still in my wallet. I'm extremely angry and worried someone has my card details.\n\n"
            "Agent: I'm sorry to hear that. Let me pull up the transaction.\n\n"
            "Customer: This is the second time this year something like this has happened. I want this marked as fraud, "
            "the charge reversed, and a new card issued today. If my account isn't protected properly I will take my "
            "business elsewhere and report this to the regulator."
        ),
        expected_highlights=["Fraud & Security routing", "Severity: high/critical"],
    ),
    SampleCase(
        sample_id="bank-balance-inquiry",
        industry="Banking",
        title="Routine balance and rates inquiry",
        is_complaint=False,
        transcript=(
            "Agent: Good afternoon, thank you for calling ResolveBank. This is Michael speaking.\n\n"
            "Customer: Hi Michael. I'd like to check my account balance and see if my recent deposit has cleared.\n\n"
            "Agent: Your current balance is $3,542.18 and yes, your deposit from Monday has cleared.\n\n"
            "Customer: Great, thank you. I also wanted to ask about your current interest rates on savings accounts.\n\n"
            "Agent: Our high-yield savings account offers 4.25% APY with a minimum balance of $1,000.\n\n"
            "Customer: That sounds good. What would I need to do to open one?\n\n"
            "Agent: I can help you set that up right now. It only takes a few minutes.\n\n"
            "Customer: That would be wonderful. Let's do it."
        ),
        expected_highlights=["Classified as non-complaint", "No routing required"],
    ),
    SampleCase(
        sample_id="insurance-claim-delay",
        industry="Insurance",
        title="Hospital claim reimbursement delayed",
        is_complaint=True,
        transcript=(
            "Agent: Thank you for calling NexaCover Insurance claims support.\n\n"
            "Customer: I filed a reimbursement claim for a hospital stay six weeks ago and it is still stuck in "
            "processing. I have called three times, uploaded the documents twice, and every time I'm told someone "
            "will call me back and nobody does. I'm losing money on interest because I paid the hospital bill myself.\n\n"
            "Agent: I'm sorry for the inconvenience. Let me check the claim status.\n\n"
            "Customer: This is ridiculous. The policy clearly covers this procedure. If I don't get a decision this week "
            "I will escalate to the insurance ombudsman."
        ),
        expected_highlights=["Claim handling dispute", "Severity: medium/high", "Ombudsman escalation signal"],
    ),
    SampleCase(
        sample_id="insurance-policy-question",
        industry="Insurance",
        title="Routine policy coverage question",
        is_complaint=False,
        transcript=(
            "Agent: Hello, this is NexaCover Insurance. How can I help you today?\n\n"
            "Customer: Hi. I'm planning a trip abroad next month and I wanted to check whether my current policy "
            "covers medical emergencies outside the country.\n\n"
            "Agent: Yes, your plan includes emergency medical coverage abroad up to $100,000.\n\n"
            "Customer: Perfect. And is there any paperwork I need before traveling?\n\n"
            "Agent: Just carry your policy number; you can call our 24-hour assistance line from anywhere.\n\n"
            "Customer: That's very helpful. Thank you so much."
        ),
        expected_highlights=["Classified as non-complaint"],
    ),
    SampleCase(
        sample_id="it-sla-outage",
        industry="IT Enterprise",
        title="Repeated platform outages breaching SLA",
        is_complaint=True,
        transcript=(
            "Agent: Hello, this is the enterprise support desk at NexaStack. How can I help?\n\n"
            "Customer: I'm the operations lead at one of your enterprise clients. Your platform has had three outages "
            "this month, including one during our month-end close. Our teams failed to process shipments and we lost "
            "revenue. This breaches the 99.9% uptime SLA we signed.\n\n"
            "Agent: I understand, let me open a priority ticket.\n\n"
            "Customer: We already have two open tickets that nobody has updated in a week. I'm sick and tired of chasing "
            "your support queue. If we don't get an RCA and a remediation plan this week, we are escalating to our "
            "legal team and evaluating alternative vendors."
        ),
        expected_highlights=["Service delivery issue", "Severity: high", "Escalations routing"],
    ),
    SampleCase(
        sample_id="it-vendor-billing",
        industry="IT Enterprise",
        title="Overcharged on enterprise software licenses",
        is_complaint=True,
        transcript=(
            "Agent: Thank you for contacting NexaStack billing support.\n\n"
            "Customer: Our latest invoice charges us for 250 user licenses, but our agreement covers 180 users. "
            "We were overcharged by more than four thousand dollars. This is the second consecutive month with an "
            "incorrect charge, and each time I'm told it will be fixed and it never is.\n\n"
            "Agent: I apologize for that. Let me review the contract on file.\n\n"
            "Customer: Please do. I want the incorrect charges reversed and a credit note issued. "
            "If this keeps happening we will not renew."
        ),
        expected_highlights=["Billing & Fees routing", "Severity: medium"],
    ),
    SampleCase(
        sample_id="it-onboarding-help",
        industry="IT Enterprise",
        title="Routine onboarding assistance request",
        is_complaint=False,
        transcript=(
            "Agent: Hi, this is NexaStack technical support. What can I do for you?\n\n"
            "Customer: Hi. We just provisioned a new workspace for our data team and I wanted to confirm the steps "
            "for inviting additional users and setting role permissions.\n\n"
            "Agent: Sure, I can walk you through it. You add users from the admin console and assign roles there.\n\n"
            "Customer: Great. Is there documentation I can share with the team?\n\n"
            "Agent: Yes, the onboarding guide is in the help center, and I can email you the link.\n\n"
            "Customer: Perfect, thanks a lot."
        ),
        expected_highlights=["Classified as non-complaint"],
    ),
]


def get_samples_by_industry() -> dict[str, List[SampleCase]]:
    grouped: dict[str, List[SampleCase]] = {}
    for case in SAMPLE_CASES:
        grouped.setdefault(case.industry, []).append(case)
    return grouped
