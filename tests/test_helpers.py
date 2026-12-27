import json
from pathlib import Path
from collections.abc import Iterable

VALID_CSV = Path(__file__).resolve().parents[1] / "examples" / "valid_csv.csv"

VALID_EXCEL = Path(__file__).resolve().parents[1] / "examples" / "valid_excel.xlsx"

INVALID_DOCUMENT = Path(__file__).resolve().parents[1] / "examples" / "invalid_doc.docx"


class ScriptExhausted(AssertionError):
    """A command asked for more input than the test scripted."""


class TestConsole:
    """Fake console to use during testing, inputs can be manually inserted"""

    def __init__(self, inputs: Iterable[str] = ()) -> None:
        self.responses = list(inputs)
        self.prompts: list[str] = []
        self.output: list[str] = []

    def ask(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if not self.responses:
            raise ScriptExhausted(f"no scripted answer for prompt {prompt!r}")
        return self.responses.pop(0)

    def say(self, text: str = "") -> None:
        self.output.append(text)

    @property
    def text(self) -> str:
        return "\n".join(self.output)
