# Fiber photometry: eLabFTW metadata to NWB

This demo writes synthetic session metadata to your `Fibo` experiment category,
reads that metadata back through MetaRelay, and uses it to create a local NWB
file with the `ndx-fiber-photometry` extension.

MetaRelay 0.1.0 does not include built-in fiber-photometry schemas or an NWB
converter. This repository supplies the custom `demo.fiber_photometry_session`
schema and explicitly maps its fields to extension objects. The schema covers
the subset used in this example, rather than the full extension specification.

```mermaid
flowchart LR
    A["Synthetic session.json"] --> B["MetaRelay Record"]
    B --> C["eLabFTW experiment in Fibo"]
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

## 1. Install the photometry dependencies

From the repository root:

```sh
uv sync --locked --group photometry
```

The `photometry` group includes `ndx-fiber-photometry==0.2.4`,
`ndx-ophys-devices==0.3.1`, NumPy, and PyNWB. Its versions are recorded in
`uv.lock`. Include `--group photometry` in the commands below.

## 2. Set up the public eLabFTW instance

1. Open the [public eLabFTW demo](https://demo.elabftw.net/). Under
   **Organic Synthesis Laboratory**, click **Login as Admin**.
2. Click the user initials in the top-right corner, then navigate to
   **Settings > API Keys**.
3. Generate an API key with write access. Give it a recognizable name, such as
   `MetaRelay photometry demo`, and copy the generated key. See the
   [eLabFTW API key instructions](https://doc.elabftw.net/docs/usage/api/#generating-a-key)
   for more detail.
4. In the terminal where you will run the demo, set the environment variables
   below. Replace the token placeholder with your generated key. The public
   instance's API root is
   `https://demo.elabftw.net/api/v2`, and TLS verification should be enabled:

   ```sh
   export METARELAY_ELABFTW_TOKEN='paste-your-generated-api-key-here'
   export METARELAY_ELABFTW_API_URL='https://demo.elabftw.net/api/v2'
   export METARELAY_ELABFTW_VERIFY_TLS=true
   ```

5. From the repository root, run the connection check in that same terminal:

   ```sh
   uv run --locked --group photometry python scripts/elabftw/check_connection.py
   ```

   A successful check prints:

   ```text
   Successfully connected to eLabFTW using MetaRelay.
   ```

6. Return to the public instance, still logged in as the **Organic Synthesis
   Laboratory** admin. Open **Experiment > Experiment categories**, add a
   category named exactly `Fibo`, and save it. If `Fibo` already exists you
   do not need to do anything further.

MetaRelay reads the exported variables through `ElabFTWConfig()`. Keep using
the same terminal for the remaining commands. The `Fibo` category must belong
to the same team as your API key.

**MetaRelay does not create categories!**

## 3. Write the session metadata to eLabFTW

With the public instance configured above, run:

```sh
uv run --locked --group photometry python scripts/elabftw/fiber_photometry_demo.py write Fibo
```

This creates a new experiment named `Fiber photometry demo` with a unique suffix
and writes a record named `session-metadata`. The record's schema is registered
in Python before the write. MetaRelay stores the structured payload and renders
it into the experiment's body and extra fields.

The script immediately reads the payload back and checks it against the input.
Keep the printed logical path, for example:

```text
Fibo/Fiber photometry demo abc123def456
```

The actual suffix will differ. The entry remains in eLabFTW for inspection.
By default, each invocation generates a unique experiment name and creates a
new experiment.

Use `--entry` to choose the experiment name yourself:

```sh
uv run --locked --group photometry python scripts/elabftw/fiber_photometry_demo.py write Fibo --entry "My photometry session"
```

- If `My photometry session` does not exist under `Fibo`, the command creates
  it and writes the `session-metadata` record.
- After that write succeeds, running the same command again targets the same
  experiment and raises a conflict because `session-metadata` already exists.
- Choose a new entry name, or omit `--entry`, to write a separate experiment.

**This example always uses `WriteMode.CREATE`.** The script does not expose
MetaRelay's `UPSERT` or `FORCE` modes, so it cannot update or overwrite an
existing `session-metadata` record. Supplying `--entry` alone does not cause
a conflict; attempting to create a record that already exists does.

You can supply another JSON file with `--metadata path/to/session.json`.
It must match this demo's schema and retain `"synthetic": true`.

## 4. Read it back and export an NWB file

Replace the example path with the path printed by your write command:

```sh
uv run --locked --group photometry python scripts/elabftw/fiber_photometry_demo.py export "Fibo/Fiber photometry demo abc123def456"
```

This command starts a new Python process, registers the same schema, and calls
`session.read_record()` against eLabFTW. It builds the NWB objects from that
stored record, without loading the original input JSON.

The resulting `.nwb` file is saved under `artifacts/fiber_photometry/`; its full
path is printed. To choose a filename, add `--output artifacts/my-session.nwb`.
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
uv run --locked --group photometry python
```

Then replace the filename below with your exported file:

```python
import ndx_fiber_photometry  # registers the extension types
from pynwb import NWBHDF5IO

with NWBHDF5IO("artifacts/my-session.nwb", "r", load_namespaces=True) as io:
    nwb = io.read()
    print(nwb.subject.subject_id)
    setup = nwb.lab_meta_data["fiber_photometry"].fiber_photometry_table
    print(setup.to_dataframe())
    print(nwb.acquisition["signal_fluorescence"].data.shape)  # (300, 1)
    print(nwb.notes)  # includes the MetaRelay source record checksum
```

Keep the file open while accessing its datasets; they are loaded from HDF5.

Generated files under `artifacts/` are ignored by Git.
