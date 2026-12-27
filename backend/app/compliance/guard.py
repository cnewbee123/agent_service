from dataclasses import dataclass

from app.core.config import load_yaml


@dataclass(frozen=True)
class GuardDecision:
    allowed: bool
    reason: str = ""
    template_key: str = ""


def guard_in(question: str) -> GuardDecision:
    config = load_yaml("compliance.yaml")
    for pattern in config["guard_in_patterns"]:
        if pattern in question:
            key = "product_recommend"
            if pattern in {"能不能赔", "保证理赔"}:
                key = "guaranteed_claim"
            elif pattern == "代填健康告知":
                key = "health_disclosure"
            return GuardDecision(False, "non_compliant", key)
    return GuardDecision(True)


def check_banned_phrases(answer: str) -> bool:
    config = load_yaml("compliance.yaml")
    return not any(phrase in answer for phrase in config["banned_phrases"])


def append_disclaimer(answer: str, kind: str = "qa") -> str:
    config = load_yaml("compliance.yaml")
    disclaimer = config["disclaimers"][kind]
    if disclaimer in answer:
        return answer
    return f"{answer.rstrip()}\n\n{disclaimer}"


def refusal_text(template_key: str) -> str:
    config = load_yaml("compliance.yaml")
    body = config["refusal_templates"][template_key]
    channels = "；".join(config["official_channels"])
    return f"{body} 官方渠道：{channels}"
