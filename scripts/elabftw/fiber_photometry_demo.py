"""Write synthetic photometry metadata with MetaRelay, then export it to NWB."""

import argparse
from collections.abc import Callable
from contextlib import closing
import json
from pathlib import Path
import sys
from typing import Literal
from urllib.parse import urlsplit
from uuid import uuid4

import numpy as np
from ndx_fiber_photometry import (
    FiberPhotometry,
    FiberPhotometryIndicators,
    FiberPhotometryResponseSeries,
    FiberPhotometryTable,
)
from ndx_ophys_devices import (
    ExcitationSource,
    ExcitationSourceModel,
    FiberInsertion,
    Indicator,
    OpticalFiber,
    OpticalFiberModel,
    Photodetector,
    PhotodetectorModel,
)
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from pynwb import NWBFile, NWBHDF5IO, validate
from pynwb.file import Subject

from metarelay import (
    ConfigurationError,
    LogicalPath,
    MetaRelayError,
    Record,
    Session,
    StoredRecord,
    WriteMode,
    connect,
    register_schema,
)
from metarelay.backends.elabftw import ElabFTWConfig

SCHEMA_ID = "demo.fiber_photometry_session"
RECORD_ID = "session-metadata"
EXAMPLE = Path(__file__).resolve().parents[2] / "examples/fiber_photometry/session.json"


class MetadataModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class FiberMetadata(MetadataModel):
    location: str
    core_diameter_in_um: float = Field(gt=0)
    numerical_aperture: float = Field(gt=0, le=1)
    insertion_position_ap_in_mm: float
    insertion_position_ml_in_mm: float
    insertion_position_dv_in_mm: float
    depth_in_mm: float = Field(gt=0)
    position_reference: str
    hemisphere: Literal["left", "right"]


class PhotometryMetadata(MetadataModel):
    # This is a demo schema, not a built-in MetaRelay or complete NDX schema.
    synthetic: Literal[True]
    subject_id: str
    species: str
    session_id: str
    session_description: str
    session_start_time: AwareDatetime
    indicator_label: str
    fiber: FiberMetadata
    signal_excitation_wavelength_in_nm: float = Field(gt=0)
    control_excitation_wavelength_in_nm: float = Field(gt=0)
    emission_wavelength_in_nm: float = Field(gt=0)
    sampling_rate_hz: float = Field(gt=0)
    sample_count: int = Field(ge=2, le=100_000)


register_schema(SCHEMA_ID, 1, PhotometryMetadata)


def open_session(local: Path | None) -> Session:
    if local is not None:
        local.mkdir(parents=True, exist_ok=True)
        return connect(local.resolve().as_uri())

    config = ElabFTWConfig()
    if not config.api_url:
        raise ConfigurationError("Set METARELAY_ELABFTW_API_URL to your instance's /api/v2 URL.")
    host = urlsplit(config.api_url).netloc
    return connect(f"elabftw://{host}/experiments", config)


def write_metadata(
    args: argparse.Namespace,
    session_factory: Callable[[Path | None], Session] = open_session,
) -> None:
    metadata = PhotometryMetadata.model_validate_json(args.metadata.read_text())
    record = Record(
        schema_id=SCHEMA_ID,
        schema_version=1,
        record_id=RECORD_ID,
        context={"subject_id": metadata.subject_id, "session_id": metadata.session_id},
        payload=metadata.model_dump(mode="json"),
    )
    folders = LogicalPath.parse(getattr(args, "folder", ""))
    entry = args.entry or f"Fiber photometry demo {uuid4().hex[:12]}"
    path = LogicalPath((args.category, *folders.parts, entry))
    with closing(session_factory(args.local)) as session:
        container = session.ensure_container(path, holds_records=True)
        print(f"Created/opened entry: {path} (native ID: {container.native_id})", flush=True)
        session.write_record(path, record, mode=WriteMode.CREATE)
        stored = session.read_record(path, RECORD_ID)
        if stored.record.payload != record.payload:
            raise MetaRelayError("The metadata read back differs from the submitted payload.")

    print("Photometry metadata written and read back successfully.")
    print(f"Logical path for export: {path}")
    print(f"Record ID: {RECORD_ID}")


def make_nwb(stored: StoredRecord) -> NWBFile:
    metadata = PhotometryMetadata.model_validate(stored.record.payload)
    provenance = {
        "synthetic": True,
        "metarelay_destination": stored.receipt.destination,
        "metarelay_path": str(stored.receipt.container.path),
        "record_id": stored.record.record_id,
        "record_checksum": stored.receipt.checksum,
    }
    nwb = NWBFile(
        session_description=metadata.session_description,
        identifier=f"{metadata.session_id}-{uuid4().hex}",
        session_id=metadata.session_id,
        session_start_time=metadata.session_start_time,
        notes=json.dumps(provenance),
    )
    nwb.subject = Subject(
        subject_id=metadata.subject_id,
        species=metadata.species,
        description="Synthetic demo subject; no actual animal data.",
    )

    fiber_model = OpticalFiberModel(
        name="demo_fiber_model",
        manufacturer="Synthetic demo hardware",
        numerical_aperture=metadata.fiber.numerical_aperture,
        core_diameter_in_um=metadata.fiber.core_diameter_in_um,
    )
    insertion = metadata.fiber.model_dump(
        exclude={"location", "numerical_aperture", "core_diameter_in_um"}
    )
    fiber = OpticalFiber(
        name="fiber_1", model=fiber_model, fiber_insertion=FiberInsertion(**insertion)
    )
    detector_model = PhotodetectorModel(
        name="demo_detector_model",
        manufacturer="Synthetic demo hardware",
        detector_type="Photodiode",
    )
    detector = Photodetector(name="detector_1", model=detector_model)
    nwb.add_device_model(fiber_model)
    nwb.add_device_model(detector_model)
    nwb.add_device(fiber)
    nwb.add_device(detector)

    indicator = Indicator(name="indicator_1", label=metadata.indicator_label)
    table = FiberPhotometryTable(
        name="fiber_photometry_table", description="Synthetic signal and control channel setup."
    )
    channels = (
        ("signal", metadata.signal_excitation_wavelength_in_nm),
        ("control", metadata.control_excitation_wavelength_in_nm),
    )
    for name, wavelength in channels:
        source_model = ExcitationSourceModel(
            name=f"{name}_led_model",
            manufacturer="Synthetic demo hardware",
            source_type="LED",
            excitation_mode="one-photon",
        )
        source = ExcitationSource(name=f"{name}_led", model=source_model)
        nwb.add_device_model(source_model)
        nwb.add_device(source)
        table.add_row(
            location=metadata.fiber.location,
            excitation_wavelength_in_nm=wavelength,
            emission_wavelength_in_nm=metadata.emission_wavelength_in_nm,
            indicator=indicator,
            optical_fiber=fiber,
            excitation_source=source,
            photodetector=detector,
        )
    nwb.add_lab_meta_data(
        FiberPhotometry(
            name="fiber_photometry",
            fiber_photometry_table=table,
            fiber_photometry_indicators=FiberPhotometryIndicators(indicators=[indicator]),
        )
    )

    # Synthetic voltages demonstrate storage and links, not biological analysis.
    times = np.arange(metadata.sample_count) / metadata.sampling_rate_hz
    rng = np.random.default_rng(0)
    for row, (name, _) in enumerate(channels):
        amplitude = 0.03 if name == "signal" else 0.01
        trace = 0.5 + amplitude * np.sin(2 * np.pi * times)
        trace += rng.normal(0, 0.002, metadata.sample_count)
        region = table.create_fiber_photometry_table_region(
            region=[row], description=f"Setup row for the synthetic {name} channel."
        )
        nwb.add_acquisition(
            FiberPhotometryResponseSeries(
                name=f"{name}_fluorescence",
                description=f"Synthetic {name} trace for a software demo; not recorded data.",
                data=trace.reshape(-1, 1),
                unit="volts",
                starting_time=0.0,
                rate=metadata.sampling_rate_hz,
                fiber_photometry_table_region=region,
            )
        )
    return nwb


def export_nwb(
    args: argparse.Namespace,
    session_factory: Callable[[Path | None], Session] = open_session,
) -> None:
    output = args.output or Path(f"artifacts/fiber_photometry/demo_{uuid4().hex[:12]}.nwb")
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}. Choose a new --output path.")

    # Read from MetaRelay again; the exporter does not use the input JSON file.
    with closing(session_factory(args.local)) as session:
        stored = session.read_record(LogicalPath.parse(args.path), RECORD_ID)
    if stored.record.schema_id != SCHEMA_ID or stored.record.schema_version != 1:
        raise MetaRelayError("The stored record does not use the demo photometry schema v1.")
    nwb = make_nwb(stored)
    output.parent.mkdir(parents=True, exist_ok=True)
    with NWBHDF5IO(str(output), "w") as io:
        io.write(nwb)

    errors = validate(path=output)
    if errors:
        raise ValueError("NWB validation failed:\n" + "\n".join(str(error) for error in errors))
    with NWBHDF5IO(str(output), "r", load_namespaces=True) as io:
        loaded = io.read()
        table = loaded.lab_meta_data["fiber_photometry"].fiber_photometry_table
        if len(table) != 2 or loaded.subject.subject_id != nwb.subject.subject_id:
            raise ValueError("The NWB metadata readback did not match the exported session.")
        for name in ("signal_fluorescence", "control_fluorescence"):
            if not np.array_equal(loaded.acquisition[name].data[:], nwb.acquisition[name].data):
                raise ValueError(f"The NWB data readback did not match: {name}.")

    print(f"Read MetaRelay record: {args.path}/{RECORD_ID}")
    print(f"NWB file: {output.resolve()}")
    print("NWB schema validation and metadata/data readback passed.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Use a local MetaRelay directory for offline practice.")
    commands = parser.add_subparsers(dest="command", required=True)
    write = commands.add_parser("write", help="Create an entry and write synthetic session metadata.")
    write.add_argument("category", help="Existing eLabFTW experiment category, e.g. Fibo.")
    write.add_argument("--metadata", type=Path, default=EXAMPLE)
    write.add_argument("--entry", help="Entry name; defaults to a unique demo name.")
    write.set_defaults(action=write_metadata)
    export = commands.add_parser("export", help="Read stored metadata and create a validated NWB file.")
    export.add_argument("path", help="Logical path printed by the write command.")
    export.add_argument("--output", type=Path, help="New .nwb file; defaults to a unique path in artifacts/.")
    export.set_defaults(action=export_nwb)
    args = parser.parse_args()
    try:
        args.action(args)
    except (MetaRelayError, OSError, ValueError) as error:
        print(f"Photometry demo failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
