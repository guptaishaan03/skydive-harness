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


def test_quartz_failure_never_promotes_mss_grab_to_granted(monkeypatch):
    """The A1 fake-green bug (retroactive validation, both axes): if
    the Quartz preflight cannot run, the old code fell back to an mss
    grab and called any sized grab 'granted' — but macOS can return a
    sized frame with restricted content. Must report unknown."""
    import ctypes
    import sys
    import types as _types

    def no_quartz(_path):
        raise OSError("cannot load Quartz")

    monkeypatch.setattr(ctypes, "CDLL", no_quartz)

    class _Shot:
        width = 1920

    class _Mss:
        monitors = [None, object()]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def grab(self, _monitor):
            return _Shot()

    fake_mss = _types.ModuleType("mss")
    fake_mss.mss = _Mss
    monkeypatch.setitem(sys.modules, "mss", fake_mss)

    results = check_permissions(system="Darwin", ax_probe=lambda: True)
    screen = [r for r in results if r.name == "Screen Recording"][0]
    assert screen.status == "unknown"


def test_accessibility_denied_is_named_with_its_setting():
    results = check_permissions(
        system="Darwin", screen_probe=lambda: True, ax_probe=lambda: False
    )
    denied = [r for r in results if r.status == "denied"]
    assert len(denied) == 1 and denied[0].name == "Accessibility"
    assert "Accessibility" in format_report(results)


def test_exit_code_values():
    from harness.permissions import PermissionResult, exit_code

    def r(status):
        return PermissionResult("X", status, "s", "g")

    assert exit_code([r("granted"), r("granted")]) == 0
    assert exit_code([r("granted"), r("denied")]) == 2
    assert exit_code([r("unknown")]) == 3
    assert exit_code([r("unsupported")]) == 3
    assert exit_code([]) == 3  # nothing verified is not success


def test_templates_carry_only_legal_statuses():
    from harness.permissions import ACCESSIBILITY, SCREEN

    legal = {"granted", "denied", "unknown", "unsupported"}
    assert SCREEN.status in legal and ACCESSIBILITY.status in legal
