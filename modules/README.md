# ZEROONE Modular Architecture

The platform is split into bounded contexts while preserving the current API
contracts during migration:

- `virtual_office/`: office simulation, agents, task planning and live events.
- `erp/`: tenant-aware ERP bounded context (companies, users, suppliers,
  products, purchase orders, invoices and reports).
- `crm/`, `projects/`, `documents/`, `ai/`: reserved seams for the next slices.

`api/app.py` is the composition root. Cross-module behavior must go through
explicit services/events; do not import database models from another module.
