"""Write photometry metadata to GitHub, then read it back and export NWB."""

import argparse
from pathlib import Path
import sys

from metarelay import MetaRelayError, Session
from scripts.elabftw.fiber_photometry_demo import EXAMPLE, export_nwb, write_metadata
from scripts.github.check_connection import open_session


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--destination", required=True,
        help="github://owner/repo@branch/optional-prefix; repository and branch must exist.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    write = commands.add_parser("write", help="Write synthetic metadata to a new repository folder.")
    write.add_argument("category", metavar="collection", help="Top-level folder below the URI prefix.")
    write.add_argument("--folder", default="", help="Parent folders within the collection, e.g. 'Study/Subject001'.")
    write.add_argument("--metadata", type=Path, default=EXAMPLE)
    write.add_argument("--entry", help="Final container folder name; defaults to a unique demo name.")
    write.set_defaults(action=write_metadata)
    export = commands.add_parser("export", help="Read a GitHub record and create a local NWB file.")
    export.add_argument("path", help="Logical path printed by the write command, without the URI prefix.")
    export.add_argument("--output", type=Path)
    export.set_defaults(action=export_nwb)
    args = parser.parse_args(argv)
    args.local = None

    def open_github(_local: Path | None) -> Session:
        return open_session(args.destination)

    try:
        args.action(args, session_factory=open_github)
    except (MetaRelayError, OSError, ValueError) as error:
        print(f"Photometry demo failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
