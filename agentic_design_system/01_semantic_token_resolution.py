"""
Simple Semantic Token Resolution Example
Resolves semantic design tokens (e.g., color.surface.primary, space.md) through
primitive values and theme modes so agents use intent-based tokens rather than
raw hex codes or magic numbers.
Run: python agentic_design_system/01_semantic_token_resolution.py
"""

PRIMITIVES = {
    "palette.slate.900": "#0f172a",
    "palette.slate.100": "#f1f5f9",
    "palette.blue.600": "#2563eb",
    "palette.blue.400": "#60a5fa",
    "scale.space.4": "16px",
    "scale.space.6": "24px",
}

THEMES = {
    "light": {
        "color.bg.primary": "palette.slate.100",
        "color.text.primary": "palette.slate.900",
        "color.action.primary": "palette.blue.600",
        "space.card.padding": "scale.space.4",
    },
    "dark": {
        "color.bg.primary": "palette.slate.900",
        "color.text.primary": "palette.slate.100",
        "color.action.primary": "palette.blue.400",
        "space.card.padding": "scale.space.6",
    },
}


def resolve_token(token_name: str, theme: str = "light") -> dict:
    theme_map = THEMES.get(theme, THEMES["light"])
    prim_ref = theme_map.get(token_name)
    if not prim_ref:
        return {"ok": False, "token": token_name, "error": "Unknown semantic token"}
    value = PRIMITIVES.get(prim_ref)
    return {
        "ok": True,
        "token": token_name,
        "theme": theme,
        "primitive": prim_ref,
        "resolved_value": value,
    }


if __name__ == "__main__":
    print("Light action:", resolve_token("color.action.primary", "light"))
    print("Dark action:", resolve_token("color.action.primary", "dark"))
    print("Dark card padding:", resolve_token("space.card.padding", "dark"))
