"""Check the real LabArchives backend against MetaRelay's local fake API."""

from contextlib import closing
import json
from pathlib import Path

import pytest

pytest.importorskip("labapi", reason="Enable the labarchives dependency group to run these tests.")

import requests
from pynwb import NWBHDF5IO

from metarelay import LogicalPath
from metarelay.testing.labarchives_fake import FakeLabArchives, serve_fake
from scripts.elabftw.fiber_photometry_demo import RECORD_ID
from scripts.labarchives import check_connection, fiber_photometry_demo
import scripts.labarchives.login as login_helper


@pytest.fixture
def fake_labarchives(monkeypatch):
    fake = FakeLabArchives(akid="demo-key-id", akpass="demo-access-password")
    fake.add_user("demo@example.org", auth_code="demo-login-code", notebooks=["Fibo"])
    with serve_fake(fake) as api_url:
        monkeypatch.setenv("METARELAY_LABARCHIVES_AKID", "demo-key-id")
        monkeypatch.setenv("METARELAY_LABARCHIVES_AKPASS", "demo-access-password")
        monkeypatch.setenv("METARELAY_LABARCHIVES_API_URL", api_url)
        begin_login = login_helper.begin_login
        callbacks = []

        def browser_login(*args, **kwargs):
            challenge = begin_login(*args, **kwargs)
            # Follow the fake browser-login endpoint as far as its redirect.
            # The same helper then parses the URL pasted by a real person.
            with requests.get(challenge.auth_url, allow_redirects=False, timeout=5) as response:
                assert response.is_redirect
                callbacks.append(response.headers["Location"])
            return challenge

        monkeypatch.setattr(login_helper, "begin_login", browser_login)
        monkeypatch.setattr(login_helper, "getpass", lambda prompt: callbacks[-1])
        yield api_url


def test_connection_lists_notebooks_after_browser_login(fake_labarchives, capsys):
    assert check_connection.main([]) == 0
    output = capsys.readouterr().out
    assert "Successfully connected to LabArchives" in output
    assert "  Fibo" in output


@pytest.mark.parametrize("folder", ["", "Fiber photometry/demo-mouse-001"], ids=["root", "nested"])
def test_labarchives_record_exports_to_nwb(fake_labarchives, tmp_path: Path, folder: str):
    arguments = ["write", "Fibo", "--entry", "Synthetic session", "--folder", folder]
    path = LogicalPath(("Fibo", *LogicalPath.parse(folder).parts, "Synthetic session"))
    assert fiber_photometry_demo.main(arguments) == 0
    with closing(login_helper.login()) as session:
        # Every intermediate node must be a folder; the final node is a page.
        parent = LogicalPath(("Fibo",))
        for name in LogicalPath.parse(folder).parts:
            children = session.list_containers(parent)
            assert len(children) == 1
            assert children[0].name == name
            assert not children[0].holds_records
            parent = children[0].path
        pages = session.list_containers(parent)
        assert len(pages) == 1
        assert pages[0].path == path
        assert pages[0].holds_records
        stored = session.read_record(path, RECORD_ID)
    assert stored.receipt.backend == "labarchives"
    assert stored.receipt.backend_ids["attachment_entry_id"]
    assert stored.receipt.backend_ids["preview_entry_id"]
    assert stored.receipt.container.holds_records

    # CREATE also protects records stored through the LabArchives adapter.
    assert fiber_photometry_demo.main(arguments) == 1
    output = tmp_path / "labarchives-session.nwb"
    assert fiber_photometry_demo.main([
        "export", str(path), "--output", str(output)
    ]) == 0
    with NWBHDF5IO(str(output), "r", load_namespaces=True) as io:
        nwb = io.read()
        provenance = json.loads(nwb.notes)
        assert provenance["metarelay_destination"].startswith("labarchives://")
        assert provenance["metarelay_path"] == str(path)
        assert provenance["record_checksum"] == stored.receipt.checksum
        assert nwb.subject.subject_id == stored.record.payload["subject_id"]
        assert nwb.acquisition["signal_fluorescence"].data.shape == (300, 1)


def test_login_rejects_a_different_callback_address(fake_labarchives, monkeypatch, capsys):
    monkeypatch.setattr(
        login_helper, "getpass",
        lambda prompt: "https://example.invalid/callback?email=demo&auth_code=hidden-code",
    )
    assert check_connection.main([]) == 1
    error = capsys.readouterr().err
    assert "does not match the requested callback" in error
    assert "hidden-code" not in error
