"""Local test: Supervisor Agent orchestration end to end.

Exercises classification, routing into the complaints tool, and the final
AgentResponse — including the fallback path if the small local model does
not emit a tool call.

Run from the repository root (Windows PowerShell), with the virtual
environment active and Ollama running:

    $env:PYTHONPATH="src;."
    python scripts/test_supervisor_agent.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent.parent))

from complaint_system.agents import SupervisorAgent
from complaint_system.config.loader import ConfigurationLoader
from complaint_system.sample_data import SAMPLE_CASES


def run_case(supervisor: SupervisorAgent, case) -> None:
    print(f"\n=== {case.title} ({case.industry}) ===")
    response = supervisor.process_transcript(case.transcript)

    print(f"is_complaint:    {response.is_complaint}")
    print(f"summary:         {response.summary[:220]}")
    if response.complaint_response:
        cr = response.complaint_response
        print(f"severity:        {cr.severity}")
        print(f"category:        {cr.category}")
        print(f"routing_group:   {cr.routing_group}")

    if response.is_complaint != case.is_complaint:
        print(
            "NOTE: classification differs from the sample expectation "
            f"(expected complaint={case.is_complaint}). Review the reasoning above."
        )


def main() -> None:
    criteria = ConfigurationLoader.load_from_default()
    supervisor = SupervisorAgent(criteria)

    complaint_case = next(c for c in SAMPLE_CASES if c.sample_id == "bank-late-fee")
    non_complaint_case = next(c for c in SAMPLE_CASES if c.sample_id == "bank-balance-inquiry")

    run_case(supervisor, complaint_case)
    run_case(supervisor, non_complaint_case)

    print("\nSupervisor Agent orchestration test finished.")
    print("Check the two blocks above: complaint sample should classify as complaint "
          "with a severity/category/routing result; inquiry sample should classify as non-complaint.")


if __name__ == "__main__":
    main()
