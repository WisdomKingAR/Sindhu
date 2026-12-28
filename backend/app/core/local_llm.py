"""The planner's fixed choices, answered by a small model on this computer.

decide() has the same shape as llm.decide, so nothing else changes. The model is only
ever allowed to pick one of the listed letters, so it cannot write a number or a query.
When it is unsure, or cannot run, the hosted decision model is asked instead.

The libraries and the model are loaded on the first call. See docs/16.
"""

import json
import logging
import threading
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

from app.core import llm
from app.core.config import get_settings
from app.core.llm import Choice, LLMError
from app.core.planner_prompt import LETTERS, described_prompt, prompt

logger = logging.getLogger(__name__)

TRAINED_MARK = "sindhu_planner.json"  # written beside a model trained for this job
_lock = threading.Lock()  # one question at a time: the model uses every core


@lru_cache
def load(name: str):
    """The tokenizer, the model, and, if trained for this job, the choices it knows."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    mark = Path(name) / TRAINED_MARK
    trained = json.loads(mark.read_text(encoding="utf-8")) if mark.exists() else None
    tokenizer = AutoTokenizer.from_pretrained(name, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        name, local_files_only=True, dtype=torch.float32
    )
    return tokenizer, model.eval(), trained


def choose(text: str, questions: dict[str, dict], name: str) -> dict[str, Choice]:
    """One pass over the text, then one letter for each question in turn."""
    import torch

    tokenizer, model, trained = load(name)

    # A letter is a position in the list, so a changed list would be read wrongly.
    if trained and any(
        trained["options"].get(f) != list(q["criteria"]) for f, q in questions.items()
    ):
        raise ValueError("The model was trained on a different list of choices")

    def encode(part: str):
        return torch.tensor([tokenizer.encode(part, add_special_tokens=False)])

    start = (
        prompt(text, list(questions)) if trained else described_prompt(text, questions)
    )
    found = {}
    pending = encode(start)  # not yet read by the model
    past = None
    with torch.inference_mode():
        for field, question in questions.items():
            # One pass reads the last letter together with the next field's name.
            pending = torch.cat([pending, encode(f" {field}=")], dim=1)
            out = model(pending, past_key_values=past, use_cache=True)
            past = out.past_key_values
            options = list(question["criteria"])
            ids = [encode(LETTERS[i])[0, 0].item() for i in range(len(options))]
            chances = torch.softmax(out.logits[0, -1, ids], dim=-1).tolist()
            best = max(range(len(options)), key=chances.__getitem__)
            found[field] = Choice(
                options[best], chances[best], dict(zip(options, chances, strict=True))
            )
            pending = encode(LETTERS[best])
    return found


def needed(answers: dict[str, Choice]) -> list[str]:
    """The fields the plan will rest on, given what the text is about."""
    fields = ["request", "domain"]
    if "follow_up" in answers:
        fields.append("follow_up")
    if answers["request"].choice not in ("data", "missing"):
        return ["request"]
    if answers["domain"].choice == "ocean":
        return [*fields, "ocean_intent", "ocean_metric"]
    return [*fields, "intent", "metric"]


def decide(
    text: str, questions: dict[str, dict], hosted: Callable | None = None
) -> dict[str, Choice]:
    """The local answer, or the hosted one when the local model is not sure."""
    hosted = hosted or llm.decide
    settings = get_settings()
    try:
        with _lock:
            answers = choose(text, questions, settings.local_model)
    except Exception as error:  # noqa: BLE001  any local failure uses the hosted one
        logger.warning("Local planner failed: %s", type(error).__name__)
        return hosted(text, questions)
    unsure = [
        f for f in needed(answers) if answers[f].confidence < settings.local_confidence
    ]
    if unsure:
        try:
            second = hosted(text, questions)
        except LLMError:
            logger.info("Planned locally: hosted model unreachable")
            return answers  # the confidence rules will ask the user if need be
        logger.info("Planned by the hosted model: local unsure of %d", len(unsure))
        return second
    logger.info("Planned locally")
    return answers
