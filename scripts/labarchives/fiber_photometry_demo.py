"""Write photometry metadata to LabArchives, then read it back and export NWB."""

import argparse
from pathlib import Path
import sys

from metarelay import MetaRelayError, Session
from scripts.elabftw.fiber_photometry_demo import EXAMPLE, export_nwb, write_metadata
from scripts.labarchives.login import DEFAULT_CALLBACK_URL, login


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--callback-url", default=DEFAULT_CALLBACK_URL)
    commands = parser.add_subparsers(dest="command", required=True)
    write = commands.add_parser("write", help="Write synthetic metadata to a new notebook page.")
    write.add_argument("category", metavar="notebook", help="Exact name of an existing notebook.")
    write.add_argument(
        "--folder",
        default="",
        help="Parent folder path within the notebook, e.g. 'Study/Subject001'. Missing folders are created.",
    )
    write.add_argument("--metadata", type=Path, default=EXAMPLE)
    write.add_argument("--entry", help="Page name; defaults to a unique demo name.")
    write.set_defaults(action=write_metadata)
    export = commands.add_parser("export", help="Read a stored record and create a local NWB file.")
    export.add_argument("path", help="Logical path printed by the write command.")
    export.add_argument("--output", type=Path)
    export.set_defaults(action=export_nwb)
    args = parser.parse_args(argv)
    args.local = None

    def open_labarchives(_local: Path | None) -> Session:
        return login(args.callback_url)

    try:
        args.action(args, session_factory=open_labarchives)
    except (MetaRelayError, OSError, ValueError) as error:
        print(f"Photometry demo failed: {error}", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nLabArchives login cancelled.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
