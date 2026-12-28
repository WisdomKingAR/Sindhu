"""The text the local model reads and writes. Training and serving share this file.

The model answers one line, a letter for each question: " request=A language=B ...".
A letter is the option's position in features/planner/choices.py.
"""

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def prompt(text: str, names: list[str]) -> str:
    """What a trained model reads. It already knows what each letter means."""
    return f"Sort: {text}\nFields: {' '.join(names)}\nAnswer:"


def described_prompt(text: str, questions: dict[str, dict]) -> str:
    """For an untrained model, which needs every question and option spelled out."""
    lines = [next(iter(questions.values()))["instructions"].split(".")[0] + "."]
    for name, question in questions.items():
        lines.append(f"{name}: {question['instructions'].rsplit('. ', 1)[-1]}")
        options = question["criteria"].items()
        lines += [
            f"  {LETTERS[i]} = {meaning}" for i, (_, meaning) in enumerate(options)
        ]
    lines.append("Reply with one letter for each name.")
    return "\n".join(lines) + f"\nText: {text}\nAnswer:"


def answer_line(questions: dict[str, dict], picked: dict[str, str]) -> str:
    """The line a model should write. An option not given is written as the first."""
    parts = []
    for name, question in questions.items():
        options = list(question["criteria"])
        index = options.index(picked[name]) if name in picked else 0
        parts.append(f" {name}={LETTERS[index]}")
    return "".join(parts)
