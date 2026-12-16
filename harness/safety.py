from __future__ import annotations

from collections.abc import Callable

from .types import IRREVERSIBLE, Action


class SafetyGate:
    """Irreversible actions (send/delete/pay/submit) never run without an
    explicit approval callback returning True. Default: deny."""

    def __init__(self, approver: Callable[[Action], bool] | None = None):
        self.approver = approver or (lambda action: False)
        self.asked: list[Action] = []

    def allowed(self, action: Action) -> bool:
        if action.kind not in IRREVERSIBLE:
            return True
        self.asked.append(action)
        return bool(self.approver(action))
