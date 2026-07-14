# Contributing to KnowCode

We love contributions! Here's how to get started.

## Development Setup

```bash
git clone https://github.com/olanigan/knowcode
cd knowcode
uv sync
```

## Running Tests

```bash
uv run pytest
```

## Linting

```bash
uv run ruff check .
```

## Type Checking

```bash
uv run mypy knowcode/
```

## Submitting a Pull Request

1. Fork the repo and create a branch from `main`.
2. Run tests and linting before pushing.
3. Open a pull request with a clear title and description.

## Code Style

- Follow PEP 8 (enforced by Ruff).
- Keep functions focused and small.
- Use type hints for all public APIs.
- No AI-generated code without attribution.
