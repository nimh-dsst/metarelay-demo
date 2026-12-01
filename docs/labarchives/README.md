# LabArchives backend

For a complete metadata-to-NWB example, follow the
[fiber photometry workflow](fiber_photometry.md).

## Install the backend

From the repository root, install the LabArchives dependency group:

```sh
uv sync --locked --group labarchives
```

This enables MetaRelay's `labarchives` extra, which uses `labapi`.

## Configure API access

LabArchives requires an institution-issued API key pair and a browser login
with an account that can access the destination notebook. Obtain the API
credentials and the appropriate regional API URL from your institution's
LabArchives administrator or LabArchives support.

Set these variables in the terminal where you will run the commands:

```sh
export METARELAY_LABARCHIVES_AKID='your-institution-access-key-id'
export METARELAY_LABARCHIVES_AKPASS='your-institution-access-password'
export METARELAY_LABARCHIVES_API_URL='https://api.labarchives.com'
```

The URL above is the standard US example. Use your institution's API endpoint
if it differs. It is a LabArchives API base URL, without eLabFTW's `/api/v2`
suffix. `LabArchivesConfig()` reads these variables automatically.

## Check the connection

```sh
uv run --locked --group labarchives python -m scripts.labarchives.check_connection
```

The script prints a login link. Open it in your browser and sign in using your
normal LabArchives account or institutional login. After login, the browser
redirects to `http://127.0.0.1:8765/callback` with `email` and `auth_code` in
the query string.

The terminal helper does not start a web server, so the browser may report that
it cannot connect to that callback address. Copy the **complete address from
the browser's address bar**, including the query string, and paste it into the
terminal prompt. Input is hidden because the URL contains login credentials.

MetaRelay completes the login and lists accessible notebooks. Success prints
`Successfully connected to LabArchives using MetaRelay.`. This check reads
notebook names and creates no records.

If your institution requires an approved redirect address, pass it as
`--callback-url "https://your-approved-callback.example/path"`. Paste the URL
LabArchives redirects to at that address. Keep login links and callback URLs
private; the scripts do not save them. Each command starts a fresh login.

## Notebooks, folders, and pages

| Logical path | LabArchives destination |
| --- | --- |
| `Fibo` | An existing notebook named `Fibo` |
| `Fibo/Study` | A folder inside that notebook |
| `Fibo/Study/Session` with `holds_records=True` | A page inside the folder |

The photometry demo's `write` command accepts `--folder "Study/Subject001"`
to choose the page's parent directories within the notebook. It reuses existing
folders and creates missing ones. `--entry` selects the page name; omitting
`--folder` places the page at the notebook root. See the
[photometry walkthrough](fiber_photometry.md#3-write-the-session-metadata-to-labarchives)
for a complete command.

MetaRelay does not create notebooks. Create the destination notebook in
LabArchives before logging in, or use the exact name of an existing writable
notebook from the connection check. Notebook listings are loaded at login;
log in again after creating a notebook.

A record on a page is stored as a JSON attachment and a readable rich-text
preview. Records written to a folder or notebook go on its `MetaRelay records`
page. See the [upstream LabArchives guide](https://github.com/nimh-dsst/MetaRelay/blob/main/docs/labarchives.md)
for the full storage and authentication behavior.
