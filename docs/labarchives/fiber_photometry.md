# Fiber photometry: LabArchives metadata to NWB

This demo writes synthetic session metadata to a LabArchives notebook page,
reads that metadata back through MetaRelay, and uses it to create a local NWB
file with the `ndx-fiber-photometry` extension.

MetaRelay 0.1.0 does not include built-in fiber-photometry schemas or an NWB
converter. This repository supplies the custom `demo.fiber_photometry_session`
schema and explicitly maps its fields to extension objects. The schema covers
the subset used in this example, rather than the full extension specification.

```mermaid
flowchart LR
    A["Synthetic session.json"] --> B["MetaRelay Record"]
    B --> C["LabArchives page in Fibo notebook"]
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

## 1. Install the LabArchives and photometry dependencies

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) if needed.
From the repository root:

```sh
uv sync --locked --group labarchives --group photometry
```

The `labarchives` group enables MetaRelay's LabArchives backend. The `photometry`
group includes `ndx-fiber-photometry==0.2.4`, `ndx-ophys-devices==0.3.1`, NumPy,
and PyNWB. Include both groups in the commands below.

## 2. Set up LabArchives access and a notebook

1. Obtain your institution's LabArchives API access key ID and access password
   from its LabArchives administrator or LabArchives support. These are an
   institution's API credentials, separate from your personal browser login.
2. Set the environment variables in the terminal where you will run the demo:

   ```sh
   export METARELAY_LABARCHIVES_AKID='your-institution-access-key-id'
   export METARELAY_LABARCHIVES_AKPASS='your-institution-access-password'
   export METARELAY_LABARCHIVES_API_URL='https://api.labarchives.com'
   ```

   Use your institution's regional API endpoint if it differs from this US
   example. `LabArchivesConfig()` reads these variables automatically.
3. Sign in to your institution's LabArchives web application and create or
   choose a writable notebook named `Fibo`. If using another notebook, replace
   `Fibo` with its exact name in the commands and logical paths below.
   **MetaRelay does not create notebooks.**
4. From the repository root, run the connection check:

   ```sh
   uv run --locked --group labarchives --group photometry python -m scripts.labarchives.check_connection
   ```

5. Open the printed login link in your browser and sign in. LabArchives will
   redirect to `http://127.0.0.1:8765/callback?email=...&auth_code=...`.
   The script does not run a callback server, so a browser connection error at
   that local address is expected. Copy the full address, including the query
   string, from the browser's address bar and paste it into the hidden terminal
   prompt.

The check prints `Successfully connected to LabArchives using MetaRelay.` and
lists the notebooks accessible to that account. Confirm that `Fibo` is listed.
If you create the notebook after logging in, rerun the check to refresh the list.

Each command starts its own browser login; credentials and login sessions are
not saved to disk. If your API configuration requires an approved callback URL,
pass `--callback-url "https://your-approved-callback.example/path"` before
`write` or `export`, or directly after the connection-check module name.
See the [backend setup guide](README.md) for more detail.

## 3. Write the session metadata to LabArchives

```sh
uv run --locked --group labarchives --group photometry python -m scripts.labarchives.fiber_photometry_demo write Fibo --folder "Fiber photometry/demo-mouse-001"
```

Complete the browser login and paste the redirect URL as described above.
The command creates or reuses the `Fiber photometry/demo-mouse-001` folder path
inside the `Fibo` notebook. It creates a new page named `Fiber photometry demo`
with a unique suffix in that folder, then writes the `session-metadata` record.
The shared demo code registers the schema before writing.

`--folder` is a slash-separated path of folder names relative to the notebook.
Existing folders are reused and missing folders are created automatically.
The notebook itself must already exist. Without `--folder`, the page is created
at the notebook root. Folder paths must contain directories; a page cannot be
used as a parent folder.

On that page, MetaRelay creates a `session-metadata.json` attachment containing
the structured record and a rich-text entry showing its metadata as tables.
The script reads the record back and checks it against the input.

Keep the printed logical path, for example:

```text
Fibo/Fiber photometry/demo-mouse-001/Fiber photometry demo abc123def456
```

The actual suffix will differ. The page remains in LabArchives for inspection.
By default, each invocation generates a unique page name and creates a new page.

Use `--entry` to choose the page name yourself:

```sh
uv run --locked --group labarchives --group photometry python -m scripts.labarchives.fiber_photometry_demo write Fibo --folder "Fiber photometry/demo-mouse-001" --entry "My photometry session"
```

- If `My photometry session` does not exist in the selected folder, the command
  creates it and writes the `session-metadata` record.
- After that write succeeds, running the same command again targets the same
  notebook, folder, and page and raises a conflict because `session-metadata`
  already exists.
- Choose a new page name, or omit `--entry`, to write a separate page.

**This example always uses `WriteMode.CREATE`.** The script does not expose
MetaRelay's `UPSERT` or `FORCE` modes, so it cannot update or overwrite an
existing `session-metadata` record. Supplying `--entry` alone does not cause
a conflict; attempting to create a record that already exists does.

You can supply another JSON file with `--metadata path/to/session.json`.
It must match this demo's schema and retain `"synthetic": true`.

## 4. Read it back and export an NWB file

Replace the example path with the path printed by your write command:

```sh
uv run --locked --group labarchives --group photometry python -m scripts.labarchives.fiber_photometry_demo export "Fibo/Fiber photometry/demo-mouse-001/Fiber photometry demo abc123def456"
```

Complete another browser login when prompted. The command starts a new Python
process, registers the same schema, and calls `session.read_record()` against
LabArchives. It downloads the metadata attachment and builds the NWB objects
from that stored record, without loading the original input JSON.

The synthetic fluorescence traces are generated during this export step and
written into the local NWB file. The earlier write uploads metadata only;
the fluorescence traces and the NWB file are not uploaded to LabArchives.

The resulting `.nwb` file is saved under `artifacts/fiber_photometry/`; its full
path is printed. To choose a filename, add `--output artifacts/my-labarchives-session.nwb`.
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
uv run --locked --group labarchives --group photometry python
```

Then replace the filename below with your exported file:

```python
import ndx_fiber_photometry  # registers the extension types
from pynwb import NWBHDF5IO

with NWBHDF5IO("artifacts/my-labarchives-session.nwb", "r", load_namespaces=True) as io:
    nwb = io.read()
    print(nwb.subject.subject_id)
    setup = nwb.lab_meta_data["fiber_photometry"].fiber_photometry_table
    print(setup.to_dataframe())
    print(nwb.acquisition["signal_fluorescence"].data.shape)  # (300, 1)
    print(nwb.notes)  # includes the MetaRelay source record checksum
```

Keep the file open while accessing its datasets; they are loaded from HDF5.
Generated files under `artifacts/` are ignored by Git.
