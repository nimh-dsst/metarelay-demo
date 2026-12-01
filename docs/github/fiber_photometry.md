# Fiber photometry: GitHub metadata to NWB

This demo writes synthetic session metadata to a GitHub repository, reads that
metadata back through MetaRelay, and uses it to create a local NWB file with
the `ndx-fiber-photometry` extension. Metadata writes create commits on the
repository branch you select.

MetaRelay 0.1.0 does not include built-in fiber-photometry schemas or an NWB
converter. This repository supplies the custom `demo.fiber_photometry_session`
schema and explicitly maps its fields to extension objects. The schema covers
the subset used in this example, rather than the full extension specification.

```mermaid
flowchart LR
    A["Synthetic session.json"] --> B["MetaRelay Record"]
    B --> C["GitHub JSON + Markdown + index"]
    C --> D["MetaRelay read_record"]
    D --> E["NDX objects + synthetic traces"]
    E --> F["Validated local .nwb file"]
```

## What the demo contains

The [example metadata](../../examples/fiber_photometry/session.json) describes a
synthetic subject, session, indicator, implanted fiber, and two optical channels.
All identifiers, hardware, coordinates, and traces are demonstration data.

| Stored metadata | NWB representation |
| --- | --- |
| Subject and session identifiers, species, start time | `Subject` and `NWBFile` |
| Fiber diameter, numerical aperture, insertion coordinates | `OpticalFiberModel`, `OpticalFiber`, and `FiberInsertion` |
| Indicator label | `Indicator` and `FiberPhotometryIndicators` |
| Location, excitation/emission wavelengths, device links | Two rows in `FiberPhotometryTable` |
| Sampling rate and sample count | Two synthetic `FiberPhotometryResponseSeries` objects |
| Source destination, logical path, record ID, and checksum | JSON provenance in `NWBFile.notes` |

The channels share one fiber, indicator, and detector. The signal channel uses
470 nm excitation; the control uses 405 nm. Both use a 525 nm emission value.
The exporter generates 300 samples at 30 Hz for each channel and links each
response series to its corresponding setup-table row.

The voltage traces are generated examples. This demo demonstrates metadata
transport, extension-object construction, and NWB storage; it performs no
demodulation, motion correction, or biological analysis.

## 1. Install the GitHub and photometry dependencies

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) if needed.
From the repository root:

```sh
uv sync --locked --group github --group photometry
```

The `github` group enables MetaRelay's GitHub backend. The `photometry` group
includes `ndx-fiber-photometry==0.2.4`, `ndx-ophys-devices==0.3.1`, NumPy, and
PyNWB. Include both groups in the commands below.

## 2. Set up a repository, branch, and API token

1. Create or choose a test repository on GitHub. Initialize it with a README
   if it is empty, so it has an initial commit. Create a branch named
   `photometry-demo` from the initial/default branch. Select a branch whose
   rules allow direct commits with your account and token.
2. Open your GitHub **Settings > Developer settings > Personal access tokens >
   Fine-grained tokens**, then choose **Generate new token**. Name the token,
   choose an expiration, select the repository's resource owner, and restrict
   repository access to your test repository. Set repository permission
   **Contents** to **Read and write**, then generate and copy the token.
   Follow GitHub's [token setup instructions](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#creating-a-fine-grained-personal-access-token)
   if your organization requires approval.
3. Set the environment variables in the terminal where you will run the demo:

   ```sh
   export METARELAY_GITHUB_TOKEN='paste-your-generated-token-here'
   export METARELAY_GITHUB_API_URL='https://api.github.com'
   ```

   `GitHubConfig()` reads these automatically. The API URL defaults to
   `https://api.github.com`; use your institution's `https://HOST/api/v3`
   endpoint for GitHub Enterprise Server.
4. Choose a destination URI, replacing `YOUR-OWNER` and `YOUR-REPOSITORY`
   throughout this guide:

   ```text
   github://YOUR-OWNER/YOUR-REPOSITORY@photometry-demo/metadata
   ```

   Here `photometry-demo` is the existing branch and `metadata` is the path
   prefix within the repository. The prefix is created by the first write.
   Branch names containing `/` must encode it as `%2F`, for example
   `@feature%2Fphotometry`.
5. Check access to the repository and branch:

   ```sh
   uv run --locked --group github --group photometry python -m scripts.github.check_connection "github://YOUR-OWNER/YOUR-REPOSITORY@photometry-demo/metadata"
   ```

   Success starts with `Successfully connected to GitHub using MetaRelay:`.
   This check reads the repository and branch without creating files or
   commits. It does not test write permission or create the URI prefix.

MetaRelay does not create repositories or branches. A successful connection
requires an existing branch with a commit and a token that can read it. The
write step additionally requires Contents write access and compatible branch
rules. Use the same destination URI for the write and export commands.

## 3. Write the session metadata to GitHub

```sh
uv run --locked --group github --group photometry python -m scripts.github.fiber_photometry_demo --destination "github://YOUR-OWNER/YOUR-REPOSITORY@photometry-demo/metadata" write Fibo --folder "Fiber photometry/demo-mouse-001"
```

This creates or reuses the `Fibo/Fiber photometry/demo-mouse-001` directory path
under the `metadata` prefix. It then creates a uniquely named `Fiber photometry
demo` container folder and writes the `session-metadata` record. `Fibo` is an
ordinary folder here, and is created automatically when needed.

`--folder` selects slash-separated parent folders within `Fibo`. Existing
folders are reused and missing folders are created. Without `--folder`, the
container is created directly under `Fibo`.

The resulting layout on the selected GitHub branch is:

```text
metadata/
└── Fibo/
    └── Fiber photometry/
        └── demo-mouse-001/
            └── Fiber photometry demo abc123def456/
                ├── session-metadata.json
                ├── session-metadata.md
                └── .metarelay.json
```

The JSON file contains the structured record, the Markdown file is its readable
preview, and `.metarelay.json` tracks records and preview checksums. The script
registers the schema before writing, reads the record back, and checks it
against the input.

Creating a new container normally makes one index-file commit. Writing the
record then makes another commit containing the JSON, Markdown, and updated
index together. The script writes through GitHub's API, so these commits appear
on the remote branch directly. A local clone needs its usual fetch/pull to see
the new remote files.

Keep the printed logical path, for example:

```text
Fibo/Fiber photometry/demo-mouse-001/Fiber photometry demo abc123def456
```

The actual suffix will differ. This path is relative to the URI prefix: do not
prepend `metadata/` when using it in the export command. The files remain in
GitHub for inspection.

Use `--entry` to choose the final container folder name yourself:

```sh
uv run --locked --group github --group photometry python -m scripts.github.fiber_photometry_demo --destination "github://YOUR-OWNER/YOUR-REPOSITORY@photometry-demo/metadata" write Fibo --folder "Fiber photometry/demo-mouse-001" --entry "My photometry session"
```

- If that container is new, the command creates it and writes `session-metadata`.
- After that write succeeds, repeating it with the same destination, folder,
  and entry raises a conflict because the record already exists.
- Choose a new entry name, or omit `--entry`, to write a separate container.

**This example always uses `WriteMode.CREATE`.** The script does not expose
MetaRelay's `UPSERT` or `FORCE` modes, so it cannot update or overwrite an
existing `session-metadata` record. Supplying `--entry` alone does not cause
a conflict; attempting to create a record that already exists does.

You can supply another JSON file with `--metadata path/to/session.json`.
It must match this demo's schema and retain `"synthetic": true`.

## 4. Read it back and export an NWB file

Replace the example path with the path printed by your write command, and keep
the same destination URI:

```sh
uv run --locked --group github --group photometry python -m scripts.github.fiber_photometry_demo --destination "github://YOUR-OWNER/YOUR-REPOSITORY@photometry-demo/metadata" export "Fibo/Fiber photometry/demo-mouse-001/Fiber photometry demo abc123def456"
```

This starts a new Python process, registers the same schema, and calls
`session.read_record()` against GitHub. It builds the NWB objects from the
stored record, without loading the original input JSON.

The synthetic fluorescence traces are generated during this export step and
written into the local NWB file. The earlier write uploads metadata only;
neither the fluorescence traces nor the NWB file are uploaded to GitHub by
this demo. The export command creates no GitHub commits.

The resulting `.nwb` file is saved under `artifacts/fiber_photometry/`; its full
path is printed. To choose a filename, add `--output artifacts/my-github-session.nwb`.
An existing output file is preserved and causes the command to fail.

The exporter runs PyNWB's schema validation, reopens the file, and checks the
subject identifier, channel-table size, and generated trace values. Success
ends with:

```text
NWB schema validation and metadata/data readback passed.
```

## 5. Inspect the exported file

Open an interactive Python session with the photometry dependencies:

```sh
uv run --locked --group github --group photometry python
```

Then replace the filename below with your exported file:

```python
import ndx_fiber_photometry  # registers the extension types
from pynwb import NWBHDF5IO

with NWBHDF5IO("artifacts/my-github-session.nwb", "r", load_namespaces=True) as io:
    nwb = io.read()
    print(nwb.subject.subject_id)
    setup = nwb.lab_meta_data["fiber_photometry"].fiber_photometry_table
    print(setup.to_dataframe())
    print(nwb.acquisition["signal_fluorescence"].data.shape)  # (300, 1)
    print(nwb.notes)  # includes the MetaRelay source record checksum
```

Keep the file open while accessing its datasets; they are loaded from HDF5.
Generated files under `artifacts/` are ignored by Git.
