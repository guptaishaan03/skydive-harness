import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.permissions import check_permissions, format_report


def test_denied_permission_is_named_with_its_setting():
    results = check_permissions(
        system="Darwin",
        screen_probe=lambda: False,
        ax_probe=lambda: True,
    )
    denied = [r for r in results if r.status == "denied"]
    assert len(denied) == 1
    assert denied[0].name == "Screen Recording"
    assert "Screen Recording" in denied[0].setting
    report = format_report(results)
    assert "Screen Recording" in report and "FAIL" in report


def test_all_granted_is_all_green():
    results = check_permissions(
        system="Darwin",
        screen_probe=lambda: True,
        ax_probe=lambda: True,
    )
    assert all(r.status == "granted" for r in results)
    assert "OK" in format_report(results)


def test_non_mac_is_unsupported_not_fake_green():
    results = check_permissions(
        system="Linux",
        screen_probe=lambda: True,
        ax_probe=lambda: True,
    )
    assert results and all(r.status == "unsupported" for r in results)


def test_unknown_probe_is_reported_unknown_not_granted():
    def boom():
        raise RuntimeError("no such library")

    results = check_permissions(system="Darwin", screen_probe=boom, ax_probe=boom)
    assert all(r.status == "unknown" for r in results)
