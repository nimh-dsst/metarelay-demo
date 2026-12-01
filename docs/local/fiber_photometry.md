# Fiber photometry: local metadata to NWB

This demo writes synthetic session metadata to a local directory, reads that
metadata back through MetaRelay, and uses it to create a local NWB file with
the `ndx-fiber-photometry` extension. It uses MetaRelay's `file://` backend and
requires no account, API token, or server connection.

MetaRelay 0.1.0 does not include built-in fiber-photometry schemas or an NWB
converter. This repository supplies the custom `demo.fiber_photometry_session`
schema and explicitly maps its fields to extension objects. The schema covers
the subset used in this example, rather than the full extension specification.

```mermaid
flowchart LR
    A["Synthetic session.json"] --> B["MetaRelay Record"]
    B --> C["Local metadata directory"]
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

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) if needed.
From the repository root:

```sh
uv sync --locked --group photometry
```

The `photometry` group includes `ndx-fiber-photometry==0.2.4`,
`ndx-ophys-devices==0.3.1`, NumPy, and PyNWB. Its versions are recorded in
`uv.lock`. Include `--group photometry` in the commands below.

## 2. Choose a local storage directory

The shared [demo script](../../scripts/elabftw/fiber_photometry_demo.py) selects
the local backend when you supply `--local`. This guide stores MetaRelay records
under `artifacts/photometry-local`. The script creates the directory when needed.

Use that same `--local` path for both the write and export commands, placing
the option before `write` or `export`. The commands use the local backend even
if you have previously exported eLabFTW environment variables.

`Fibo` is a logical folder in this workflow. MetaRelay creates it automatically
on local disk; there is no category to create in a web interface.

## 3. Write the session metadata locally

```sh
uv run --locked --group photometry python scripts/elabftw/fiber_photometry_demo.py --local artifacts/photometry-local write Fibo
```

This creates a new container named `Fiber photometry demo` with a unique suffix
under `Fibo` and writes a record named `session-metadata`. The record's schema
is registered in Python before the write. MetaRelay stores the structured
payload and a readable preview in the local directory.

The script immediately reads the payload back and checks it against the input.
Keep the printed logical path, for example:

```text
Fibo/Fiber photometry demo abc123def456
```

The actual suffix will differ. The stored metadata remains on disk for
inspection. By default, each invocation generates a unique container name
and creates a new container.

Use `--entry` to choose the container name yourself:

```sh
uv run --locked --group photometry python scripts/elabftw/fiber_photometry_demo.py --local artifacts/photometry-local write Fibo --entry "My photometry session"
```

- If `My photometry session` does not exist under `Fibo`, the command creates
  it and writes the `session-metadata` record.
- After that write succeeds, running the same command again targets the same
  container and raises a conflict because `session-metadata` already exists.
- Choose a new entry name, or omit `--entry`, to write a separate container.

**This example always uses `WriteMode.CREATE`.** The script does not expose
MetaRelay's `UPSERT` or `FORCE` modes, so it cannot update or overwrite an
existing `session-metadata` record. Supplying `--entry` alone does not cause
a conflict; attempting to create a record that already exists does.

You can supply another JSON file with `--metadata path/to/session.json`.
It must match this demo's schema and retain `"synthetic": true`.

## 4. Read it back and export an NWB file

Replace the example path with the path printed by your write command:

```sh
uv run --locked --group photometry python scripts/elabftw/fiber_photometry_demo.py --local artifacts/photometry-local export "Fibo/Fiber photometry demo abc123def456"
```

This command starts a new Python process, registers the same schema, and calls
`session.read_record()` against the local backend. It builds the NWB objects
from that stored record, without loading the original input JSON.

The synthetic fluorescence traces are generated during this export step and
written into the NWB file. The earlier write command stores only metadata.

The resulting `.nwb` file is saved under `artifacts/fiber_photometry/`; its full
path is printed. To choose a filename, add `--output artifacts/my-local-session.nwb`.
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

with NWBHDF5IO("artifacts/my-local-session.nwb", "r", load_namespaces=True) as io:
    nwb = io.read()
    print(nwb.subject.subject_id)
    setup = nwb.lab_meta_data["fiber_photometry"].fiber_photometry_table
    print(setup.to_dataframe())
    print(nwb.acquisition["signal_fluorescence"].data.shape)  # (300, 1)
    print(nwb.notes)  # includes the MetaRelay source record checksum
```

Keep the file open while accessing its datasets; they are loaded from HDF5.
Generated files under `artifacts/` are ignored by Git.

## Validation and references

The automated integration tests create their own temporary metadata and NWB
files using MetaRelay's local backend. You can run them before or after the
walkthrough; they require no API credentials, existing local records, or
previously exported files:

```sh
uv run --locked --group photometry pytest
```

The [test suite](../../tests/test_fiber_photometry_demo.py) contains two tests:

1. **Stored metadata to NWB:** writes a custom synthetic payload, checks that
   repeating the write cannot replace the existing record, and deletes the
   input JSON before exporting. It verifies that the NWB file uses the stored
   metadata, including subject/session details, fiber properties, indicator,
   wavelengths, channel-to-device links, trace shapes and sampling rates, and
   the source record's checksum. The export command also runs NWB schema
   validation and checks that the generated trace values survive file readback.
2. **Existing output preservation:** attempts to export to an existing file,
   checks that the command fails, and verifies that the file's contents remain
   unchanged.

These tests exercise local MetaRelay storage and NWB export. Follow the
[eLabFTW walkthrough](../elabftw/fiber_photometry.md) to check public-instance
authentication, permissions, and API behavior. The `export` command performs
its own NWB validation and readback checks when you run it against either backend.

- [MetaRelay documentation](https://nimh-dsst.github.io/MetaRelay/)
- [ndx-fiber-photometry 0.2.4](https://pypi.org/project/ndx-fiber-photometry/0.2.4/)
- [Extension source and examples](https://github.com/catalystneuro/ndx-fiber-photometry)
