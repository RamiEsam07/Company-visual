"""Shared RBAC vocabulary used by ERP, office and AI actions."""
from __future__ import annotations
from dataclasses import dataclass
from fastapi import Depends, HTTPException
from modules.erp.core.tenancy import CurrentUser, get_current_user

PERMISSIONS = {
    "admin": {"*"},
    "accountant": {"erp.invoice.create", "erp.invoice.post", "erp.invoice.pay", "erp.purchase_order.manage", "erp.read", "office.task.create"},
    "viewer": {"erp.read", "office.read"},
}


def has_permission(role: str, permission: str) -> bool:
    allowed = PERMISSIONS.get(role, set())
    return "*" in allowed or permission in allowed


def require_permission(permission: str):
    def dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not has_permission(user.role, permission):
            raise HTTPException(status_code=403, detail=f"missing_permission:{permission}")
        return user
    return dependency


@dataclass(frozen=True)
class AgentContext:
    company_id: int
    user_id: int
    role: str
    agent_name: str

    def can(self, permission: str) -> bool:
        return has_permission(self.role, permission)
