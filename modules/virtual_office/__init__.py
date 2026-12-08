"""Canonical Virtual Office bounded context.

The old ``core`` and ``agents`` packages remain compatibility shims for the
first migration slice; new application code imports from this module.
"""
from modules.virtual_office.core.office import office, VirtualOffice
from modules.virtual_office.core.task import Task, TaskStatus, Role

__all__ = ["office", "VirtualOffice", "Task", "TaskStatus", "Role"]
