"""A1 — macOS permission check.

Reports Screen Recording and Accessibility status. Probes are injected
so the logic is testable anywhere; on a real Mac the default probes use
the OS APIs. Honesty rule: anything we cannot actually verify reports
`unknown` or `unsupported`, never a fake green.
"""
from __future__ import annotations

import ctypes
import platform as _platform
from collections.abc import Callable
from dataclasses import dataclass


STATUSES = ("granted", "denied", "unknown", "unsupported")


@dataclass(frozen=True)
class PermissionResult:
    name: str
    status: str  # one of STATUSES
    setting: str
    guidance: str


# Templates carry status "unknown" (= not yet checked) so a template
# can never hold a value outside the documented status set.
SCREEN = PermissionResult(
    name="Screen Recording",
    status="unknown",
    setting="System Settings → Privacy & Security → Screen Recording",
    guidance="Enable your terminal / the harness app in Screen Recording.",
)
ACCESSIBILITY = PermissionResult(
    name="Accessibility",
    status="unknown",
    setting="System Settings → Privacy & Security → Accessibility",
    guidance="Enable your terminal / the harness app in Accessibility.",
)


def _mac_screen_probe() -> bool:
    """Quartz preflight only. If it cannot load or run, the exception
    propagates and the caller reports `unknown` — there is NO weaker
    fallback. (A1 fake-green fix: an mss grab with width was promoted
    to 'granted', but macOS can return a sized frame with restricted
    content, so a sized grab does not prove the permission.)"""
    quartz = ctypes.CDLL(
        "/System/Library/Frameworks/Quartz.framework/Quartz"
    )
    return bool(quartz.CGPreflightScreenCaptureAccess())


def _mac_ax_probe() -> bool:
    apps = ctypes.CDLL(
        "/System/Library/Frameworks/ApplicationServices.framework/"
        "ApplicationServices"
    )
    return bool(apps.AXIsProcessTrusted())


def check_permissions(
    system: str | None = None,
    screen_probe: Callable[[], bool] | None = None,
    ax_probe: Callable[[], bool] | None = None,
) -> list[PermissionResult]:
    system = system or _platform.system()
    templates = [SCREEN, ACCESSIBILITY]
    if system != "Darwin":
        return [
            PermissionResult(t.name, "unsupported", t.setting,
                               "This check only applies to macOS.")
            for t in templates
        ]
    probes = [
        screen_probe or _mac_screen_probe,
        ax_probe or _mac_ax_probe,
    ]
    results = []
    for template, probe in zip(templates, probes, strict=True):
        try:
            status = "granted" if probe() else "denied"
        except Exception:
            status = "unknown"
        results.append(
            PermissionResult(template.name, status, template.setting,
                             template.guidance)
        )
    return results


def format_report(results: list[PermissionResult]) -> str:
    marks = {"granted": "OK  ", "denied": "FAIL", "unknown": "????",
             "unsupported": "N/A "}
    lines = []
    for r in results:
        line = f"[{marks[r.status]}] {r.name}: {r.status}"
        if r.status in ("denied", "unknown"):
            line += f"\n       Fix at: {r.setting}\n       {r.guidance}"
        lines.append(line)
    return "\n".join(lines)


def exit_code(results: list[PermissionResult]) -> int:
    if results and all(r.status == "granted" for r in results):
        return 0
    if any(r.status == "denied" for r in results):
        return 2
    return 3
