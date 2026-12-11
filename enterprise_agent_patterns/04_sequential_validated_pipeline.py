"""
Enterprise Sequential Pipeline with Validation Gate Example
Runs fixed stages (Intake -> Extract & Validate -> Enrich -> Output) and
stops early if required fields fail deterministic checks.
Run: python enterprise_agent_patterns/04_sequential_validated_pipeline.py
"""


def intake_and_validate(record: dict) -> tuple[bool, dict | str]:
    required = ["vendor", "amount", "currency"]
    missing = [k for k in required if not record.get(k)]
    if missing:
        return False, f"Validation failed; missing fields: {missing}"
    return True, record


def enrich_with_policy(record: dict) -> dict:
    tier = "standard" if record["amount"] < 500 else "executive_review"
    return record | {"approval_tier": tier, "ready_for_downstream": True}


def run_pipeline(raw_record: dict) -> dict:
    ok, res = intake_and_validate(raw_record)
    if not ok:
        return {"stage": "validate", "ok": False, "error": res}
    enriched = enrich_with_policy(res)
    return {"stage": "complete", "ok": True, "output": enriched}


if __name__ == "__main__":
    print("Valid record:", run_pipeline({"vendor": "Acme", "amount": 250, "currency": "USD"}))
    print("Invalid record:", run_pipeline({"vendor": "Acme", "amount": 250}))
