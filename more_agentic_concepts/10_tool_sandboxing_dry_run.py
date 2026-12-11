"""
Simple Tool Sandboxing & Dry-Run Example
Supports dry-run simulation and enforces scoped permissions before allowing
state-mutating actions.
Run: python more_agentic_concepts/10_tool_sandboxing_dry_run.py
"""


def run_action(action: str, target: str, dry_run: bool = True, allowed_scopes: set[str] | None = None) -> dict:
    allowed_scopes = allowed_scopes or {"read"}
    required_scope = "write" if action in {"scale_replicas", "update_config"} else "read"

    if dry_run:
        return {
            "mode": "dry_run",
            "preview": f"Would execute '{action}' on '{target}' (requires '{required_scope}' scope).",
            "mutated": False,
        }

    if required_scope not in allowed_scopes:
        return {
            "mode": "blocked",
            "reason": f"Missing required scope '{required_scope}'. Allowed: {sorted(allowed_scopes)}",
            "mutated": False,
        }

    return {
        "mode": "live",
        "executed": f"Executed '{action}' on '{target}'.",
        "mutated": True,
    }


if __name__ == "__main__":
    print("Dry run:", run_action("scale_replicas", "worker-pool", dry_run=True))
    print("Live without scope:", run_action("scale_replicas", "worker-pool", dry_run=False, allowed_scopes={"read"}))
    print("Live with scope:", run_action("scale_replicas", "worker-pool", dry_run=False, allowed_scopes={"read", "write"}))
