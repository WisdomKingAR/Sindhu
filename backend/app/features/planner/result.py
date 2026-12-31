"""What planning gives back: a plan, or a stop with what to keep for the next turn."""

from dataclasses import dataclass, field
from typing import Literal

from app.core.schema import Language, Place, QueryPlan
from app.features.planner import messages
from app.features.planner.messages import say


@dataclass(frozen=True)
class PlanResult:
    plan: QueryPlan
    notes: list[str] = field(default_factory=list)  # to show beside the answer
    suggestions: list[str] = field(default_factory=list)  # to offer as buttons
    # When we stop to ask: the question so far, and which of its places we asked
    # about (its position in pending.places). The next message fills it in.
    pending: QueryPlan | None = None
    asked: int | None = None
    # Set only when the decision model's refusal option stopped the question: which
    # one, and the chance it gave to forecast, advice or off topic.
    reason: str | None = None
    risk: float = 0.0


def suggestions_for(action: str, language: Language) -> list[str]:
    if action != "refuse":
        return []
    return messages.SUGGESTIONS.get(language, messages.SUGGESTIONS["en"])


def button(place: Place, language: Language) -> str:
    """A place written so that typing it back finds that same place."""
    if place.level == "unit":
        return say(
            messages.UNIT_BUTTON,
            language,
            name=place.name,
            district=place.district or "",
        )
    if place.level == "district":
        return say(messages.DISTRICT_BUTTON, language, name=place.name)
    return place.name


def stop(
    action: Literal["clarify", "refuse"],
    language: Language,
    texts: messages.Texts,
    options: list[Place] | None = None,
    pending: QueryPlan | None = None,
    asked: int | None = None,
    notes: list[str] | None = None,
    **values: str,
) -> PlanResult:
    plan = QueryPlan(
        action=action, language=language, message=say(texts, language, **values)[:500]
    )
    names = [button(place, language) for place in options or []]
    return PlanResult(
        plan,
        notes or [],
        names or suggestions_for(action, language),
        pending,
        asked,
    )
