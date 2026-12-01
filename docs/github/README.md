# GitHub backend

For a complete metadata-to-NWB example, follow the
[fiber photometry workflow](fiber_photometry.md).

## Install the backend

From the repository root:

```sh
uv sync --locked --group github
```

The `github` group enables MetaRelay's GitHub extra, which uses `httpx`.

## Configure access

Create a GitHub repository with an initial commit and choose an existing branch
that permits direct commits. The demo does not create repositories, branches,
or pull requests. A separate demo branch keeps the metadata commits together.

Create a [fine-grained personal access token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#creating-a-fine-grained-personal-access-token)
for the selected repository with **Contents: Read and write** permission. Set
these variables in the terminal where you will run the commands:

```sh
export METARELAY_GITHUB_TOKEN='paste-your-generated-token-here'
export METARELAY_GITHUB_API_URL='https://api.github.com'
```

`GitHubConfig()` reads them automatically. The API URL defaults to
`https://api.github.com`; GitHub Enterprise Server uses your institution's
`https://HOST/api/v3` endpoint. Optional settings include
`METARELAY_GITHUB_TIMEOUT` (30 seconds by default) and
`METARELAY_GITHUB_MAX_FILE_BYTES` (1 MiB by default for `write_file()`).

## Choose a destination and check the connection

A destination has this form:

```text
github://OWNER/REPOSITORY@BRANCH/optional-prefix
```

For example, after replacing the owner and repository:

```sh
uv run --locked --group github python -m scripts.github.check_connection "github://YOUR-OWNER/YOUR-REPOSITORY@photometry-demo/metadata"
```

The repository and `photometry-demo` branch must already exist. A brand-new
empty repository needs a first commit. The `metadata` prefix can be created by
the subsequent write; the connection check creates no files or commits.

Write branch names containing `/` with `%2F`, for example
`@feature%2Fphotometry`. Use the same destination URI for writing and exporting.

## Folders and records

All logical paths are relative to the URI prefix. A record in
`Fibo/Study/Session` under the `metadata` prefix is stored at:

```text
metadata/Fibo/Study/Session/
├── session-metadata.json
├── session-metadata.md
└── .metarelay.json
```

The JSON contains the structured record, the Markdown file is its readable
preview, and the index tracks records and preview checksums. Keep the index
alongside the record files. `--folder "Study/Subject001"` selects nested parent
directories; `--entry` selects the final container directory.

The backend writes directly through GitHub's Git Data API. Creating a new
container normally creates an index-file commit; the record, preview, and
updated index are then committed together. Direct writes must be allowed by
the selected branch's rules. Changes appear on GitHub immediately, and a local
clone needs its usual fetch/pull to see those remote changes.
