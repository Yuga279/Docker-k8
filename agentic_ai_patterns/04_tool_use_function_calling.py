"""
Simple Tool Use / Function Calling Pattern Example
Maps structured tool calls (name + arguments) to Python functions
and returns tool outputs cleanly.
Run: python agentic_ai_patterns/04_tool_use_function_calling.py
"""

EXCHANGE_RATES_TO_USD = {
    "USD": 1.0,
    "EUR": 1.08,
    "INR": 0.012,
}


def convert_currency(amount: float, from_curr: str, to_curr: str = "USD") -> dict:
    f = from_curr.upper()
    t = to_curr.upper()
    if f not in EXCHANGE_RATES_TO_USD or t not in EXCHANGE_RATES_TO_USD:
        return {"error": f"Unsupported currency pair: {f} -> {t}"}
    usd_val = amount * EXCHANGE_RATES_TO_USD[f]
    converted = usd_val / EXCHANGE_RATES_TO_USD[t]
    return {"amount": amount, "from": f, "to": t, "converted": round(converted, 2)}


def get_service_status(service: str) -> dict:
    statuses = {"billing": "healthy", "search": "degraded"}
    return {"service": service, "status": statuses.get(service.lower(), "unknown")}


TOOLS = {
    "convert_currency": convert_currency,
    "get_service_status": get_service_status,
}


def dispatch_tool_call(tool_call: dict) -> dict:
    fn = TOOLS.get(tool_call["name"])
    if not fn:
        return {"ok": False, "error": f"Unknown tool '{tool_call['name']}'"}
    result = fn(**tool_call.get("arguments", {}))
    return {"ok": True, "tool": tool_call["name"], "output": result}


if __name__ == "__main__":
    calls = [
        {"name": "convert_currency", "arguments": {"amount": 5000, "from_curr": "INR", "to_curr": "USD"}},
        {"name": "get_service_status", "arguments": {"service": "search"}},
    ]
    for c in calls:
        print(dispatch_tool_call(c))
