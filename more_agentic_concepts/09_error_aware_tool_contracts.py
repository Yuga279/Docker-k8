"""
Simple Error-Aware Tool Contracts Example
Returns structured status/error codes and retryable hints so an agent can
handle failures cleanly or fall back to an alternative tool.
Run: python more_agentic_concepts/09_error_aware_tool_contracts.py
"""


def primary_search_tool(query: str) -> dict:
    if "realtime" in query.lower():
        return {
            "ok": False,
            "error_code": "INDEX_STALE",
            "retryable": False,
            "message": "Primary index lags behind real-time events.",
        }
    return {"ok": True, "results": [f"Primary result for '{query}'"]}


def fallback_stream_tool(query: str) -> dict:
    return {"ok": True, "results": [f"Live stream fallback result for '{query}'"]}


def smart_retrieve(query: str) -> dict:
    res = primary_search_tool(query)
    if res["ok"]:
        return {"source": "primary", "data": res["results"]}
    if res.get("error_code") == "INDEX_STALE":
        fb = fallback_stream_tool(query)
        return {"source": "fallback_stream", "reason": res["error_code"], "data": fb["results"]}
    return {"source": "none", "error": res}


if __name__ == "__main__":
    print("Standard query:", smart_retrieve("onboarding guide"))
    print("Realtime query:", smart_retrieve("realtime checkout failures"))
