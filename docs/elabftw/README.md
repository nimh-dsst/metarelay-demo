# eLabFTW backend

For a complete metadata-to-NWB example, follow the
[fiber photometry workflow](fiber_photometry.md).

## Check the connection

The [connection script](../../scripts/elabftw/check_connection.py) uses
`ElabFTWConfig()` to read MetaRelay's standard environment variables:

| Variable | Value |
| --- | --- |
| `METARELAY_ELABFTW_TOKEN` | Your eLabFTW API key |
| `METARELAY_ELABFTW_API_URL` | Your instance's API root, ending in `/api/v2` |
| `METARELAY_ELABFTW_VERIFY_TLS` | Optional; defaults to `true` |

With these variables available in your shell, run from the repository root:

```sh
uv sync --locked
uv run python scripts/elabftw/check_connection.py
```

The project includes MetaRelay's `elabftw` extra. The script calls
`metarelay.connect()`, which authenticates with a `GET` request to
`/api/v2/users/me`, then closes the session.

Success prints `Successfully connected to eLabFTW using MetaRelay.` and exits
with status `0`. A configuration or connection failure prints an error to
standard error and exits with status `1`.

## Check writing a record

The [write check](../../scripts/elabftw/check_write.py) uses the same environment
variables. Set `METARELAY_ELABFTW_API_URL` to the public demo instance's API root
and use an API key with write access.

First, list the experiment categories available to your API key's team:

```sh
uv run python scripts/elabftw/check_write.py
```

Then pass an existing category name, replacing `Your category` below:

```sh
uv run python scripts/elabftw/check_write.py "Your category"
```

Each run with a category creates one experiment named `MetaRelay write check`
followed by a unique suffix. It registers the `demo.write_check` schema, writes
a record containing a sample message, and reads it back to verify the payload.
The experiment remains in eLabFTW for inspection; its path and numeric ID are
printed as soon as it is created, including if the later record write fails.

Success prints `Write and readback succeeded.` followed by the record JSON and
exits with status `0`. A MetaRelay error exits with status `1`.
