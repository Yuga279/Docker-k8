"""
Simple Drift Detection & Graduated Trust Example
Detects raw/unapproved values in UI code, classifies drift severity, and
enforces graduated trust (suggest-only vs PR proposal vs human sign-off).
Run: python agentic_design_system/05_drift_detection_and_trust.py
"""

import re

TRUST_LEVELS = {
    "low_risk_docs_fix": "auto_pr_draft",
    "token_swap_suggestion": "suggest_only",
    "new_component_or_breaking_change": "human_approval_required",
}


def detect_ui_drift(code_snippet: str) -> list[dict]:
    findings = []
    hex_matches = re.findall(r"#[0-9a-fA-F]{3,8}", code_snippet)
    for h in hex_matches:
        findings.append({
            "type": "raw_hex_color",
            "value": h,
            "remediation": "Replace with semantic token (e.g., color.action.primary)",
        })
    if "style={{" in code_snippet or "style={" in code_snippet:
        findings.append({
            "type": "inline_style_prop",
            "value": "inline style",
            "remediation": "Use approved layout/spacing token props or class contract",
        })
    return findings


def evaluate_writeback(change_category: str) -> dict:
    policy = TRUST_LEVELS.get(change_category, "human_approval_required")
    return {"change_category": change_category, "execution_mode": policy}


if __name__ == "__main__":
    sample_ui = '<button style={{ backgroundColor: "#2563eb", color: "#ffffff" }}>Pay</button>'
    print("Drift findings:", detect_ui_drift(sample_ui))
    print("Write-back policy:", evaluate_writeback("token_swap_suggestion"))
    print("Breaking policy:", evaluate_writeback("new_component_or_breaking_change"))
