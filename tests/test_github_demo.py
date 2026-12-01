"""Check the GitHub demo against MetaRelay's local Git Data API fake."""

from pathlib import Path
import json

import pytest

pytest.importorskip("httpx", reason="Enable the github dependency group to run these tests.")

from pynwb import NWBHDF5IO

from metarelay.testing.github_fake import FakeGitHub, serve_fake
from scripts.github import check_connection, fiber_photometry_demo


@pytest.fixture
def fake_github(monkeypatch):
    fake = FakeGitHub(token="demo-token")
    fake.add_repo(
        "demo-lab/metadata", branches=("main", "photometry/demo"),
        files={"README.md": "Demo repository\n"},
    )
    with serve_fake(fake) as api_url:
        monkeypatch.setenv("METARELAY_GITHUB_TOKEN", "demo-token")
        monkeypatch.setenv("METARELAY_GITHUB_API_URL", api_url)
        yield fake, "github://demo-lab/metadata@photometry%2Fdemo/demo-records"


def test_connection_reads_branch_without_creating_prefix(fake_github, capsys):
    fake, destination = fake_github
    before = fake.files("demo-lab/metadata", "photometry/demo")
    commits = len(fake.repo("demo-lab/metadata").commits)
    assert check_connection.main([destination]) == 0
    assert "Successfully connected to GitHub" in capsys.readouterr().out
    assert fake.files("demo-lab/metadata", "photometry/demo") == before
    assert len(fake.repo("demo-lab/metadata").commits) == commits
    assert all(method == "GET" for method, path in fake.requests)


def test_github_metadata_files_and_nwb_export(fake_github, tmp_path: Path):
    fake, destination = fake_github
    common = ["--destination", destination]
    write = [
        *common, "write", "Fibo", "--folder", "Fiber photometry/demo-mouse-001",
        "--entry", "Synthetic session",
    ]
    assert fiber_photometry_demo.main(write) == 0
    logical_path = "Fibo/Fiber photometry/demo-mouse-001/Synthetic session"
    prefix = f"demo-records/{logical_path}"
    files = fake.files("demo-lab/metadata", "photometry/demo")
    record = json.loads(files[f"{prefix}/session-metadata.json"])
    assert record["schema_id"] == "demo.fiber_photometry_session"
    assert record["payload"]["synthetic"] is True
    assert record["payload"]["fiber"]["core_diameter_in_um"] == 400.0
    assert b"indicator_label" in files[f"{prefix}/session-metadata.md"]
    assert "session-metadata" in json.loads(files[f"{prefix}/.metarelay.json"])["records"]
    assert fake.files("demo-lab/metadata", "main") == {"README.md": b"Demo repository\n"}

    commits = len(fake.repo("demo-lab/metadata").commits)
    assert fiber_photometry_demo.main(write) == 1
    assert fake.files("demo-lab/metadata", "photometry/demo") == files
    assert len(fake.repo("demo-lab/metadata").commits) == commits

    output = tmp_path / "github-session.nwb"
    assert fiber_photometry_demo.main([
        *common, "export", logical_path, "--output", str(output)
    ]) == 0
    assert len(fake.repo("demo-lab/metadata").commits) == commits
    with NWBHDF5IO(str(output), "r", load_namespaces=True) as io:
        nwb = io.read()
        provenance = json.loads(nwb.notes)
        assert provenance["metarelay_destination"] == destination
        assert provenance["metarelay_path"] == logical_path
        assert nwb.subject.subject_id == record["payload"]["subject_id"]
        assert nwb.acquisition["signal_fluorescence"].data.shape == (300, 1)


def test_connection_reports_missing_branch(fake_github, capsys):
    fake, destination = fake_github
    missing = destination.replace("@photometry%2Fdemo", "@missing")
    commits = len(fake.repo("demo-lab/metadata").commits)
    assert check_connection.main([missing]) == 1
    assert "Create it first" in capsys.readouterr().err
    assert len(fake.repo("demo-lab/metadata").commits) == commits
