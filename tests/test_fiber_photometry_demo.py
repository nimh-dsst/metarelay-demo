"""Integration checks for stored photometry metadata and NWB export."""

import json
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import numpy as np
from pynwb import NWBHDF5IO

from metarelay import LogicalPath, connect
from scripts.elabftw import fiber_photometry_demo as demo

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/elabftw/fiber_photometry_demo.py"


def run_demo(directory: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--local", str(directory), *arguments],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_export_uses_stored_metadata_and_preserves_channel_links(tmp_path: Path):
    storage = tmp_path / "metadata"
    source = tmp_path / "session.json"
    expected = json.loads(demo.EXAMPLE.read_text())
    # Values differ from the fixture so a hard-coded exporter fails.
    expected["indicator_label"] = "synthetic-test-indicator"
    expected["fiber"]["core_diameter_in_um"] = 200.0
    expected["signal_excitation_wavelength_in_nm"] = 465.0
    expected["sample_count"] = 120
    source.write_text(json.dumps(expected))
    arguments = (
        "write", "Fibo", "--entry", "Stored session", "--metadata", str(source)
    )
    written = run_demo(storage, *arguments)
    assert written.returncode == 0, written.stderr

    # A repeated write must not replace the record. Export must then
    # use the stored payload even when the original input is gone.
    changed = {**expected, "indicator_label": "replacement-must-not-be-saved"}
    source.write_text(json.dumps(changed))
    repeated = run_demo(storage, *arguments)
    assert repeated.returncode != 0
    source.unlink()

    output = tmp_path / "session.nwb"
    exported = run_demo(
        storage, "export", "Fibo/Stored session", "--output", str(output)
    )
    assert exported.returncode == 0, exported.stderr
    assert "NWB schema validation" in exported.stdout

    with closing(connect(storage.resolve().as_uri())) as session:
        stored = session.read_record(LogicalPath(("Fibo", "Stored session")), demo.RECORD_ID)

    with NWBHDF5IO(str(output), "r", load_namespaces=True) as io:
        nwb = io.read()
        assert nwb.subject.subject_id == expected["subject_id"]
        assert nwb.session_start_time.isoformat() == "2026-12-01T15:00:00+00:00"
        fiber = nwb.devices["fiber_1"]
        assert fiber.model.core_diameter_in_um == 200.0
        assert fiber.fiber_insertion.position_reference == expected["fiber"]["position_reference"]
        table = nwb.lab_meta_data["fiber_photometry"].fiber_photometry_table
        np.testing.assert_array_equal(table["excitation_wavelength_in_nm"][:], [465.0, 405.0])
        assert table["indicator"][0].label == expected["indicator_label"]
        assert table["optical_fiber"][0] is table["optical_fiber"][1]
        assert table["photodetector"][0] is table["photodetector"][1]
        for row, name in enumerate(("signal", "control")):
            series = nwb.acquisition[f"{name}_fluorescence"]
            assert series.data.shape == (120, 1)
            assert series.rate == expected["sampling_rate_hz"]
            assert series.fiber_photometry_table_region.table is table
            np.testing.assert_array_equal(series.fiber_photometry_table_region.data[:], [row])
        provenance = json.loads(nwb.notes)
        assert provenance["record_checksum"] == stored.receipt.checksum
        assert provenance["metarelay_path"] == "Fibo/Stored session"
        assert provenance["synthetic"] is True


def test_export_preserves_an_existing_output(tmp_path: Path):
    output = tmp_path / "existing.nwb"
    output.write_bytes(b"existing output")
    result = run_demo(
        tmp_path / "metadata", "export", "Fibo/Any entry", "--output", str(output)
    )
    assert result.returncode != 0
    assert "Output already exists" in result.stderr
    assert output.read_bytes() == b"existing output"
