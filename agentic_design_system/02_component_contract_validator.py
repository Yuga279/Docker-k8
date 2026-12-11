"""
Simple Component Contract & Prop Validator Example
Checks a proposed UI component selection and props against structured contracts
(allowed variants, required props, and do/don't rules) before rendering/codegen.
Run: python agentic_design_system/02_component_contract_validator.py
"""

COMPONENT_CONTRACTS = {
    "Banner": {
        "intent": "Display high-visibility status or policy notices at section/page top.",
        "variants": ["info", "warning", "danger"],
        "required_props": ["variant", "message"],
        "max_actions": 2,
    },
    "PrimaryButton": {
        "intent": "Trigger the primary workflow action on a screen or card.",
        "variants": ["solid", "outline"],
        "required_props": ["label", "onAction"],
        "max_actions": 1,
    },
}


def validate_component_spec(component: str, props: dict) -> dict:
    contract = COMPONENT_CONTRACTS.get(component)
    if not contract:
        return {"valid": False, "component": component, "errors": ["Component not in approved system registry"]}

    errors = []
    for req in contract["required_props"]:
        if req not in props or props[req] in (None, ""):
            errors.append(f"Missing required prop: '{req}'")

    variant = props.get("variant")
    if "variant" in contract["required_props"] and variant not in contract["variants"]:
        errors.append(f"Invalid variant '{variant}'. Allowed: {contract['variants']}")

    actions = props.get("actions", [])
    if len(actions) > contract["max_actions"]:
        errors.append(f"Too many actions ({len(actions)}). Max allowed: {contract['max_actions']}")

    return {"valid": len(errors) == 0, "component": component, "errors": errors}


if __name__ == "__main__":
    print("Valid Banner:", validate_component_spec("Banner", {"variant": "warning", "message": "API quota at 90%"}))
    print("Invalid Banner:", validate_component_spec("Banner", {"variant": "neon_flash", "actions": ["a1", "a2", "a3"]}))
    print("Unknown component:", validate_component_spec("CustomFloatingCard", {}))
