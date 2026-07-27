from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.database import SessionLocal, get_db
from app.db_migrate import ensure_database_ready
from app.models import RiskReport, Supplier
from app.schemas import RiskReportRead, SupplierDetail, SupplierSummary
from app.seed import seed_demo_data
from app.services.risk_engine import run_risk_assessment


def initialise_database() -> None:
    settings = get_settings()
    if settings.auto_migrate:
        ensure_database_ready(settings.database_url)
    if settings.demo_seed_enabled:
        with SessionLocal() as db:
            seed_demo_data(db)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialise_database()
    yield


app = FastAPI(title="Procure Africa Risk Check API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def supplier_query(db: Session):
    return db.query(Supplier).options(
        selectinload(Supplier.documents),
        selectinload(Supplier.platform_activity),
        selectinload(Supplier.public_information),
        selectinload(Supplier.risk_reports),
    )


def supplier_summary(supplier: Supplier) -> SupplierSummary:
    latest = supplier.risk_reports[0] if supplier.risk_reports else None
    return SupplierSummary(
        id=supplier.id,
        company_name=supplier.name,
        industry_category=supplier.category,
        location=supplier.location,
        years_in_operation=supplier.years_in_operation,
        profile_completeness=supplier.profile_completeness,
        latest_risk_score=latest.risk_score if latest else None,
        latest_risk_category=latest.risk_category if latest else None,
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/suppliers", response_model=list[SupplierSummary])
def list_suppliers(db: Session = Depends(get_db)):
    suppliers = supplier_query(db).order_by(Supplier.name).all()
    return [supplier_summary(supplier) for supplier in suppliers]


@app.get("/suppliers/{supplier_id}", response_model=SupplierDetail)
def get_supplier(supplier_id: int, db: Session = Depends(get_db)):
    supplier = supplier_query(db).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    summary = supplier_summary(supplier).model_dump()
    return SupplierDetail(
        **summary,
        documents=supplier.documents,
        platform_activity=supplier.platform_activity,
        public_information=supplier.public_information,
    )


@app.post("/suppliers/{supplier_id}/risk-check", response_model=RiskReportRead)
def run_supplier_risk_check(supplier_id: int, db: Session = Depends(get_db)):
    supplier = supplier_query(db).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    report = run_risk_assessment(supplier)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@app.get("/suppliers/{supplier_id}/risk-report/latest", response_model=RiskReportRead)
def get_latest_risk_report(supplier_id: int, db: Session = Depends(get_db)):
    report = (
        db.query(RiskReport)
        .filter(RiskReport.supplier_id == supplier_id)
        .order_by(RiskReport.created_at.desc())
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="No risk report found for supplier")
    return report
