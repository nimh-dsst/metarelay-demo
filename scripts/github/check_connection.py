"""Check access to a GitHub repository and branch using MetaRelay."""

import argparse
from contextlib import closing
import sys

from metarelay import MetaRelayError, Session, connect
from metarelay.backends.github import GitHubConfig


def open_session(destination: str) -> Session:
    return connect(destination, GitHubConfig())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", help="github://owner/repo@branch/optional-prefix")
    args = parser.parse_args(argv)
    try:
        with closing(open_session(args.destination)) as session:
            print(f"Successfully connected to GitHub using MetaRelay: {session.destination}")
    except (MetaRelayError, ValueError) as error:
        print(f"Connection failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
