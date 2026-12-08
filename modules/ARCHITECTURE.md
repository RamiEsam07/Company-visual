# First migration slice

This slice makes the real merge explicit:

1. The existing virtual-office runtime remains available at `/`, `/virtual-hq`,
   `/tasks`, `/company/state`, and `/ws/live`.
2. The previous ERP bounded context is mounted under `/erp/*` so its contracts
   cannot collide with office routes.
3. ERP persistence is isolated in its own module and database configuration;
   later slices will move it to shared PostgreSQL migrations.
4. `modules/virtual_office` is a compatibility seam. The next slice will move
   task/event services behind it without breaking the current UI.

This is an incremental migration, not a claim of production readiness.
