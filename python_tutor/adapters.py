"""Inference adapters for local models and deterministic fallback review."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import asdict
from typing import Protocol

from .analysis import AnalysisResult, Diagnostic
from .prompts import build_review_prompt


REVIEW_KEYS = [
    "what_went_wrong",
    "why_it_happens",
    "hint",
    "improvement",
    "try_this_next",
]


class InferenceAdapter(Protocol):
    def review(self, *, code: str, question: str, analysis: AnalysisResult) -> dict[str, str]:
        ...


class RuleBasedReviewer:
    """Reliable fallback when no local LLM server is configured."""

    def review(self, *, code: str, question: str, analysis: AnalysisResult) -> dict[str, str]:
        diagnostics = analysis.diagnostics[:3]
        if not diagnostics:
            return {
                "what_went_wrong": "I do not see a definite error from the automated checks.",
                "why_it_happens": (
                    "The syntax is valid, and there are no obvious beginner-level warnings. "
                    "That does not prove the logic is perfect, but it is a good sign."
                ),
                "hint": "Try testing the code with one small input, one typical input, and one edge case.",
                "improvement": (
                    "Add clear variable names or a small function if the snippet grows. Keep each step easy "
                    "to explain in your own words."
                ),
                "try_this_next": "Write down what output you expect before running the code, then compare it with the actual output.",
            }

        primary = diagnostics[0]
        return {
            "what_went_wrong": _summarize_diagnostics(diagnostics),
            "why_it_happens": _explain(primary),
            "hint": _hint(primary),
            "improvement": _improvement(primary),
            "try_this_next": _try_next(primary),
        }


class OpenAICompatibleLocalAdapter:
    """Adapter for local OpenAI-compatible servers such as Ollama, LM Studio, or vLLM."""

    def __init__(self) -> None:
        self.base_url = os.getenv("PY_TUTOR_BASE_URL", "http://localhost:11434/v1/chat/completions")
        self.model = os.getenv("PY_TUTOR_MODEL", "gpt-oss-20b")
        self.timeout = float(os.getenv("PY_TUTOR_MODEL_TIMEOUT", "45"))
        self.fallback = RuleBasedReviewer()

    def review(self, *, code: str, question: str, analysis: AnalysisResult) -> dict[str, str]:
        payload = {
            "model": self.model,
            "messages": build_review_prompt(code, question, analysis),
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        request = urllib.request.Request(
            self.base_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            return self.fallback.review(code=code, question=question, analysis=analysis)

        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            return self.fallback.review(code=code, question=question, analysis=analysis)

        if all(isinstance(parsed.get(key), str) for key in REVIEW_KEYS):
            return {key: parsed[key].strip() for key in REVIEW_KEYS}
        return self.fallback.review(code=code, question=question, analysis=analysis)


def get_adapter() -> InferenceAdapter:
    backend = os.getenv("PY_TUTOR_BACKEND", "rule").lower()
    if backend in {"openai-compatible", "openai_compatible", "local-llm", "llm"}:
        return OpenAICompatibleLocalAdapter()
    return RuleBasedReviewer()


def review_payload(code: str, question: str, *, run_code: bool, analysis: AnalysisResult) -> dict[str, object]:
    adapter = get_adapter()
    review = adapter.review(code=code, question=question, analysis=analysis)
    return {
        "review": review,
        "diagnostics": [asdict(item) for item in analysis.diagnostics],
        "analysis": {
            "syntax_ok": analysis.syntax_ok,
            "stdout": analysis.stdout,
            "stderr": analysis.stderr,
            "traceback": analysis.traceback,
            "execution_enabled": run_code,
        },
        "backend": os.getenv("PY_TUTOR_BACKEND", "rule"),
    }


def _summarize_diagnostics(diagnostics: list[Diagnostic]) -> str:
    parts = []
    for item in diagnostics:
        line = f" on line {item.line}" if item.line else ""
        parts.append(f"{item.category}{line}: {item.message}")
    return " ".join(parts)


def _explain(item: Diagnostic) -> str:
    explanations = {
        "syntax": "Python could not parse the code, so it stops before running anything.",
        "runtime": "The code starts running, but something goes wrong while Python is executing it.",
        "undefined-name": "Python needs a name to be assigned or imported before you can read from it.",
        "loop-boundary": "Indexes stop one before the collection length, so adding 1 often creates an off-by-one error.",
        "mutable-default": "Default argument values are created once, not each time the function is called.",
        "python-idiom": "The code may work, but Python has a clearer common pattern for this case.",
        "structure": "Long top-level snippets become harder to test and reuse as they grow.",
        "timeout": "A loop or blocking operation may be preventing the program from finishing.",
    }
    return explanations.get(item.category, "This is a useful place to slow down and check your assumption.")


def _hint(item: Diagnostic) -> str:
    hints = {
        "syntax": "Look just before the reported line too; missing punctuation is often on the previous line.",
        "runtime": "Read the last line of the traceback first, then work upward to find your code line.",
        "undefined-name": "Check spelling, then check whether the variable is assigned before this line runs.",
        "loop-boundary": "Print the index values your loop produces and compare them with the valid indexes.",
        "mutable-default": "Use `None` as the default, then create a new list or dict inside the function.",
        "python-idiom": "Ask whether you are checking emptiness, not the exact length.",
        "structure": "Try naming the repeated idea as a function with one clear input and output.",
        "timeout": "Look for a loop condition that never changes or input code waiting forever.",
    }
    return hints.get(item.category, "Test one tiny case and trace the value after each line.")


def _improvement(item: Diagnostic) -> str:
    if item.category == "undefined-name":
        return "Use consistent variable names and introduce each variable close to where it is first needed."
    if item.category == "loop-boundary":
        return "Prefer looping directly over items when you do not need the index: `for item in items:`."
    if item.category == "mutable-default":
        return "Write `def fn(items=None):` and set `items = []` inside when it is `None`."
    if item.category == "syntax":
        return "Fix the parse error first, then run the code again before changing the logic."
    return "Make one small change, rerun, and confirm whether the output moved closer to your expectation."


def _try_next(item: Diagnostic) -> str:
    if item.category == "syntax":
        return "After fixing the syntax, add one print statement to confirm the first important value."
    if item.category == "runtime":
        return "Reproduce the error with the smallest input that still fails, then inspect that one case."
    if item.category == "loop-boundary":
        return "Write the valid indexes for a three-item list on paper, then compare them with your loop."
    return "Explain what each line should do in plain English, then run the code and compare."
