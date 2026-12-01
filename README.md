# metarelay-demo

A repository for validating the published [MetaRelay package](https://pypi.org/project/metarelay/)
and demonstrating its capabilities with reproducible examples. The upstream project
is [nimh-dsst/MetaRelay](https://github.com/nimh-dsst/MetaRelay); its PyPI owner is
`nimh.dsst`.

MetaRelay provides a common Python interface for writing schema-validated NWB
metadata to local disk, electronic lab notebooks, and GitHub. This repository
uses **uv** for Python environments, package installation, and execution.

## Setup with uv

Install uv using the official [uv installation instructions](https://docs.astral.sh/uv/getting-started/installation/).
MetaRelay requires **Python 3.12 or newer**. From the repository directory, run:

```sh
uv sync --locked
uv run python -c "from importlib.metadata import version; print(version('metarelay'))"
```

`uv sync --locked` creates the local `.venv` environment and installs the versions
recorded in `uv.lock`. The project selects Python 3.12 through `.python-version`;
uv can download it if needed. Dependencies are declared in `pyproject.toml`.

The version check should print `0.1.0`. These examples target MetaRelay 0.1.0,
a pre-alpha release whose API may change.

## Capabilities

- Register custom, versioned Pydantic schemas to validate metadata records.
- Organize records in logical containers using the same interface across backends.
- Write metadata with a readable preview and read records back.
- Use write receipts when updating records to detect conflicting changes.

The [package documentation](https://nimh-dsst.github.io/MetaRelay/) describes these
backends and their configuration:

| Destination | Installation | Prerequisites |
| --- | --- | --- |
| [Local disk (`file://`)](docs/local/README.md) | Base package above | A writable directory |
| [LabArchives](docs/labarchives/README.md) | `uv add "metarelay[labarchives]==0.1.0"` | LabArchives access and browser authentication |
| [eLabFTW](docs/elabftw/README.md) | `uv add "metarelay[elabftw]==0.1.0"` | An eLabFTW instance and API credentials |
| [GitHub](docs/github/README.md) | `uv add "metarelay[github]==0.1.0"` | Repository access and a suitable token |

The destination links lead to this repository's backend guides.

## Fiber photometry workflow

The [eLabFTW fiber photometry demo](docs/elabftw/fiber_photometry.md) writes
synthetic session metadata to eLabFTW, reads it back through MetaRelay, and
exports a validated NWB file using `ndx-fiber-photometry`. It includes a custom
demo schema and an explicit mapping to NWB extension objects; MetaRelay 0.1.0
does not yet provide those built in. The
[local fiber photometry guide](docs/local/fiber_photometry.md) covers the same
metadata and NWB export workflow using local storage.
The [LabArchives guide](docs/labarchives/fiber_photometry.md) covers browser
login, notebook pages, and the same metadata-to-NWB workflow.
The [GitHub guide](docs/github/fiber_photometry.md) covers token setup,
repository branches and folders, and the same metadata-to-NWB workflow.

## Demonstration: write, read, and update local metadata

After setup, run this command in a POSIX shell, such as bash or zsh. It registers
a small schema, writes a record, reads it back, and updates it using the original
write receipt. It uses a temporary directory that is removed when the example
finishes, so no account or credentials are needed.

```sh
uv run python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import BaseModel, ConfigDict, Field

from metarelay import LogicalPath, Record, connect, register_schema


class Acquisition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sample_id: str
    file_count: int = Field(ge=0)


register_schema("demo.acquisition", 1, Acquisition)

with TemporaryDirectory(prefix="metarelay-demo-") as directory:
    session = connect(Path(directory).resolve().as_uri())
    location = LogicalPath(("Demo study", "Acquisitions"))
    session.ensure_container(location)

    record = Record(
        schema_id="demo.acquisition",
        schema_version=1,
        record_id="acquisition-001",
        payload={"sample_id": "sample-001", "file_count": 3},
    )
    receipt = session.write_record(location, record)
    stored = session.read_record(location, record.record_id)
    assert stored.record.payload == record.payload
    print("Read:", stored.record.payload)

    updated = Record(
        schema_id=record.schema_id,
        schema_version=record.schema_version,
        record_id=record.record_id,
        payload={"sample_id": "sample-001", "file_count": 4},
    )
    session.write_record(location, updated, prior_receipt=receipt)
    stored = session.read_record(location, record.record_id)
    assert stored.record.payload == updated.payload
    print("Updated:", stored.record.payload)
PY
```

Expected output:

```text
Read: {'sample_id': 'sample-001', 'file_count': 3}
Updated: {'sample_id': 'sample-001', 'file_count': 4}
```

This example checks schema registration, container creation, local storage,
readback, and an update using a receipt. Remote backends require separate
validation with configured services. Keep credentials out of version control.

For more examples, see the upstream [quickstart](https://nimh-dsst.github.io/MetaRelay/quickstart.html)
and [examples](https://nimh-dsst.github.io/MetaRelay/examples.html). Repository
instructions for GPT-6.1 sol are in [AGENTS.md](AGENTS.md).

## AI usage statement

This repository was constructed with the help of Codex using HHS ChatGPT 6.1 Sol
Extra High Thinking. All outputs were reviewed and verified by the human
authors, who take full responsibility for the content of this repository.
