"""Log in to LabArchives and list accessible notebooks without writing."""

import argparse
from contextlib import closing
import sys

from metarelay import ROOT, MetaRelayError
from scripts.labarchives.login import DEFAULT_CALLBACK_URL, login


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--callback-url", default=DEFAULT_CALLBACK_URL)
    args = parser.parse_args(argv)
    try:
        with closing(login(args.callback_url)) as session:
            notebooks = session.list_containers(ROOT)
            print("Successfully connected to LabArchives using MetaRelay.")
            print("Accessible notebooks:")
            for notebook in notebooks:
                print(f"  {notebook.name}")
            if not notebooks:
                print("  No notebooks are currently accessible to this account.")
    except (MetaRelayError, ValueError) as error:
        print(f"Connection failed: {error}", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nLabArchives login cancelled.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
