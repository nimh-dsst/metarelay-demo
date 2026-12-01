"""Check eLabFTW authentication using MetaRelay's environment defaults."""

import sys
from urllib.parse import urlsplit

from metarelay import ConfigurationError, MetaRelayError, connect
from metarelay.backends.elabftw import ElabFTWConfig


def main() -> int:
    try:
        config = ElabFTWConfig()
        if not config.api_url:
            raise ConfigurationError(
                "Set METARELAY_ELABFTW_API_URL to your eLabFTW API root "
                "(https://your-instance.example/api/v2)."
            )

        host = urlsplit(config.api_url).netloc
        session = connect(f"elabftw://{host}/experiments", config)
        session.close()
    except MetaRelayError as error:
        print(f"Connection failed: {error}", file=sys.stderr)
        return 1

    print("Successfully connected to eLabFTW using MetaRelay.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
