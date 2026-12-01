# Instructions for GPT-6.1 sol

## Repository purpose

This repository validates the `metarelay` package from `nimh-dsst`, published
on PyPI by `nimh.dsst`. Its primary deliverable is `README.md`, which
demonstrates MetaRelay's capabilities through clear, reproducible examples.

## Package management

- Use [uv](https://docs.astral.sh/uv/) for Python environments, dependencies,
  and command execution.
- Include the official [uv installation instructions](https://docs.astral.sh/uv/getting-started/installation/)
  in the README.
- Use `uv run` to execute Python commands. Use `uv add` for dependencies when
  a `pyproject.toml` exists; otherwise use `uv venv` and `uv pip install`.
- Keep `uv.lock` tracked if a uv project is introduced. Do not commit virtual
  environments, credentials, or generated private data.

## Documentation and validation

- Keep `README.md` as the main demonstration and setup guide; do not create a
  second README that differs only in filename capitalization.
- Verify package identity, supported Python versions, installation commands,
  and public APIs against PyPI and the publisher's documentation before
  describing them as supported.
- Demonstrate actual MetaRelay capabilities with concise examples and explain
  their inputs, outputs, and prerequisites.
- Prefer small, locally reproducible examples. Clearly identify optional
  services, credentials, and any examples that have not been executed.
- Run practical checks with uv when possible and report what was verified.
  Do not invent APIs, expected output, or successful validation results.
- Keep changes focused on validating MetaRelay and maintaining its README.
