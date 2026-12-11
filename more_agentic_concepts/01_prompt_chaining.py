"""
Simple Prompt Chaining (Sequential Pipeline) Example
Passes structured output from stage 1 -> stage 2 -> stage 3 along a fixed path.
Run: python more_agentic_concepts/01_prompt_chaining.py
"""


def stage1_extract_points(raw_incident: str) -> dict:
    return {
        "service": "checkout-api",
        "symptom": "HTTP 504 gateway timeouts during flash sale",
        "raw": raw_incident,
    }


def stage2_root_cause_hypothesis(extracted: dict) -> dict:
    return extracted | {
        "hypothesis": "Database connection pool exhaustion under burst traffic",
        "mitigation": "Increase pool size slightly and enable request queuing/backoff",
    }


def stage3_format_status_update(analysis: dict) -> str:
    return (
        f"[{analysis['service']}] Issue: {analysis['symptom']}. "
        f"Likely cause: {analysis['hypothesis']}. "
        f"Next step: {analysis['mitigation']}."
    )


if __name__ == "__main__":
    incident = "At 14:00 UTC checkout-api returned 504s for 4 minutes when traffic spiked."
    s1 = stage1_extract_points(incident)
    s2 = stage2_root_cause_hypothesis(s1)
    s3 = stage3_format_status_update(s2)
    print(s3)
