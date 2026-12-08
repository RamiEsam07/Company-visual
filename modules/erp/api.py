"""ERP API composition root for the modular application."""
from modules.erp.core.database import Base, engine
from modules.erp import models  # noqa: F401: register SQLAlchemy models
from modules.erp.routers import auth, companies, suppliers, products, purchase_orders, invoices, reports
from modules.ai.router import router as ai_router
from modules.virtual_office import models as virtual_office_models  # noqa: F401

ERP_ROUTERS = [
    auth.router,
    companies.router,
    suppliers.router,
    products.router,
    purchase_orders.router,
    invoices.router,
    reports.router,
    ai_router,
]


def initialize_erp() -> None:
    """Create development tables; production will replace this with migrations."""
    Base.metadata.create_all(bind=engine)
