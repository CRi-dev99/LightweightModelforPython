# Local Python Learning Code Reviewer

A lightweight local web app that helps adult beginner Python learners understand what went wrong in their code and how to improve it.

The app has no required third-party dependencies. It runs with Python's standard library and includes:

- A browser UI with a code editor, learner question box, and sectioned review output.
- Static Python checks using `ast`.
- Automatic execution checks in a timed Docker sandbox.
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

## Sandboxed Execution

Every review attempts to run the learner's code in a timed Docker sandbox. Install and start Docker Desktop before reviewing code if you want runtime tracebacks.

The default sandbox uses:

- `--network none`
- `--memory 128m`
- `--cpus 0.5`
- `--pids-limit 64`
- `--read-only`
- a small `/tmp` filesystem
- a 3-second timeout from the reviewer

The default Docker image is:

```powershell
python:3.12-slim
```

You can pre-download it with:

```powershell
docker pull python:3.12-slim
```

For local development tests only, you can choose the lightweight subprocess executor:

```powershell
$env:PY_TUTOR_EXECUTOR = "subprocess"
python app.py
```

Use Docker for classroom or learner-facing use.

## Tests

```powershell
python -m unittest discover -s tests
```

In this Codex workspace:

```powershell
C:\Users\Cristian\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m unittest discover -s tests
```
