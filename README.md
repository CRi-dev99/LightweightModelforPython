# Local Python Learning Code Reviewer

A lightweight local web app that helps adult beginner Python learners understand what went wrong in their code and how to improve it.

The app has no required third-party dependencies. It runs with Python's standard library and includes:

- A browser UI with a code editor, learner question box, and sectioned review output.
- Static Python checks using `ast`.
- Optional local execution checks with a timeout.
- A pluggable inference adapter.
- A deterministic rule-based fallback when no local model server is running.
- JSONL review-example storage for future LoRA/fine-tuning data.

## Run

Use any available Python 3.10+ interpreter:

```powershell
python app.py
```

In this Codex workspace, Python is available at:

```powershell
C:\Users\Cristian\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe app.py
```

Then open:

```text
http://127.0.0.1:8000
```

## Local Model Backend

By default the app uses the safe rule-based reviewer. To use a local OpenAI-compatible model server:

```powershell
$env:PY_TUTOR_BACKEND = "openai-compatible"
$env:PY_TUTOR_MODEL = "gpt-oss-20b"
$env:PY_TUTOR_BASE_URL = "http://localhost:11434/v1/chat/completions"
python app.py
```

This is designed for local/open tooling. `gpt-oss` weights are not served through the OpenAI API or ChatGPT.

## Optional Execution Checks

Code execution is disabled unless the server environment explicitly opts in:

```powershell
$env:PY_TUTOR_ENABLE_EXEC = "1"
python app.py
```

Execution runs snippets in an isolated subprocess with a short timeout. Treat it as a local learning aid, not a production-grade sandbox.

## Tests

```powershell
python -m unittest discover -s tests
```

In this Codex workspace:

```powershell
C:\Users\Cristian\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m unittest discover -s tests
```
