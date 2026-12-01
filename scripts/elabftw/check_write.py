"""Create a demo eLabFTW experiment, write one record, and read it back."""

import argparse
import sys
from contextlib import closing
from urllib.parse import urlsplit
from uuid import uuid4

from pydantic import BaseModel, ConfigDict

from metarelay import (
    ROOT,
    ConfigurationError,
    LogicalPath,
    MetaRelayError,
    Record,
    WriteMode,
    connect,
    register_schema,
)
from metarelay.backends.elabftw import ElabFTWConfig


class WriteCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str


register_schema("demo.write_check", 1, WriteCheck)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "category",
        nargs="?",
        help="Existing experiment category. Omit to list categories without writing.",
    )
    args = parser.parse_args()

    try:
        config = ElabFTWConfig()
        if not config.api_url:
            raise ConfigurationError(
                "Set METARELAY_ELABFTW_API_URL to your eLabFTW API root "
                "(https://your-instance.example/api/v2)."
            )

        host = urlsplit(config.api_url).netloc
        with closing(connect(f"elabftw://{host}/experiments", config)) as session:
            if args.category is None:
                categories = session.list_containers(ROOT)
                if not categories:
                    raise ConfigurationError(
                        "No usable experiment categories found. "
                        "Create a category in eLabFTW, then rerun."
                    )
                print("Available experiment categories:")
                for category in categories:
                    print(f"  {category.name}")
                print("Rerun with a category name to create a demo experiment.")
                return 0

            path = LogicalPath(
                (args.category, f"MetaRelay write check {uuid4().hex[:12]}")
            )
            container = session.ensure_container(path, holds_records=True)
            print(f"Created experiment: {path}", flush=True)
            print(f"eLabFTW ID: {container.native_id}", flush=True)

            record = Record(
                schema_id="demo.write_check",
                schema_version=1,
                record_id="write-check",
                payload={"message": "Hello from the MetaRelay eLabFTW write check."},
            )
            session.write_record(path, record, mode=WriteMode.CREATE)
            stored = session.read_record(path, record.record_id)
            if stored.record.payload != record.payload:
                raise MetaRelayError("The record read back differs from the test payload.")

            print("Write and readback succeeded.")
            print(stored.record.model_dump_json(indent=2))
    except MetaRelayError as error:
        print(f"Write check failed: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
