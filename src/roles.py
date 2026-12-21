"""Roles and permissions of the administration panel (checked on the server for every request).

super_admin  everything, including users, backup / restore, audit log
editor       knowledge base, campus service modules, support tickets, quality dashboard
analyst      read-only: analytics and the quality dashboard (may run the benchmark)

A permission is a short string. ``can(role, permission)`` is the only place that decides.
"""

from __future__ import annotations

from typing import Dict, FrozenSet

ROLES = ("super_admin", "editor", "analyst")

PERMISSIONS: Dict[str, FrozenSet[str]] = {
    "super_admin": frozenset({
        "kb.edit", "kb.history", "kb.rollback", "analytics.view", "analytics.clear", "quality.view", "quality.run",
        "modules.edit", "tickets.manage", "users.manage", "audit.view", "backup.manage"}),
    "editor": frozenset({
        "kb.edit", "kb.history", "kb.rollback", "analytics.view", "quality.view", "quality.run", "modules.edit",
        "tickets.manage"}),
    "analyst": frozenset({"analytics.view", "quality.view", "quality.run"}),
}


def can(role: str, permission: str) -> bool:
    return permission in PERMISSIONS.get(role, frozenset())
