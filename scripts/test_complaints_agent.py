"""Local test: Complaints Agent only.

Run from the repository root (Windows PowerShell), with the virtual
environment active and Ollama running:

    $env:PYTHONPATH="src;."
    python scripts/test_complaints_agent.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.complaints.agent_logic import ComplaintsAgentLogic, get_model_config


def main() -> None:
    cfg = get_model_config()
    print("Model provider config:")
    for key, value in cfg.items():
        print(f"  {key}: {value}")

    transcript_path = Path(__file__).parent.parent / "sample_transcripts" / "late_fee_complaint.txt"
    transcript = transcript_path.read_text(encoding="utf-8")

    print("\nInvoking Complaints Agent (this calls the local model)...")
    logic = ComplaintsAgentLogic()
    response = logic.process(transcript, ["late fee", "frustrated"])

    print("\nComplaints Agent response:")
    print(response.to_json())

    expected = {"low", "medium", "high", "critical"}
    if response.severity not in expected:
        print(f"WARNING: unexpected severity '{response.severity}'")
        sys.exit(1)

    print("\nComplaints Agent test passed.")


if __name__ == "__main__":
    main()
