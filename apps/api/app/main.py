from contextlib import asynccontextmanager
from datetime import date
from typing import Literal

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.database import SessionLocal, get_db
from app.db_migrate import ensure_database_ready
from app.models import AuditLog, RiskReport, Supplier, SupplierDocument
from app.models.enums import DocumentProcessingStatus, ExtractionStatus
from app.schemas import (
    DocumentIntakeRead,
    DocumentStatusRead,
    RiskReportRead,
    SupplierDetail,
    SupplierSummary,
)
from app.seed import seed_demo_data
from app.services.document_evidence import add_document_evidence, ensure_supplier_document_evidence
from app.services.document_intake import (
    MAX_DOCUMENT_BYTES,
    demo_source_uri,
    safe_filename,
    validate_content_type,
    validate_document_type,
)
from app.services.document_validation import document_statuses
from app.services.report_export import build_markdown_export, build_report_export, export_filename
from app.services.risk_engine import run_risk_assessment
from app.services.text_extraction import DeterministicTextExtractor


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
        selectinload(Supplier.documents).selectinload(SupplierDocument.evidence_items),
        selectinload(Supplier.platform_activity),
        selectinload(Supplier.public_information),
        selectinload(Supplier.risk_reports),
    )


def supplier_or_404(supplier_id: int, db: Session) -> Supplier:
    supplier = supplier_query(db).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return supplier


def latest_report_or_404(supplier_id: int, db: Session) -> RiskReport:
    report = (
        db.query(RiskReport)
        .filter(RiskReport.supplier_id == supplier_id)
        .order_by(RiskReport.created_at.desc())
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="No risk report found for supplier")
    return report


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
    supplier = supplier_or_404(supplier_id, db)
    summary = supplier_summary(supplier).model_dump()
    return SupplierDetail(
        **summary,
        documents=supplier.documents,
        platform_activity=supplier.platform_activity,
        public_information=supplier.public_information,
    )


@app.post("/suppliers/{supplier_id}/risk-check", response_model=RiskReportRead)
def run_supplier_risk_check(supplier_id: int, db: Session = Depends(get_db)):
    supplier = supplier_or_404(supplier_id, db)

    ensure_supplier_document_evidence(db, supplier)
    report = run_risk_assessment(supplier)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@app.get("/suppliers/{supplier_id}/risk-report/latest", response_model=RiskReportRead)
def get_latest_risk_report(supplier_id: int, db: Session = Depends(get_db)):
    return latest_report_or_404(supplier_id, db)


@app.get("/suppliers/{supplier_id}/documents/status", response_model=list[DocumentStatusRead])
def get_document_statuses(supplier_id: int, db: Session = Depends(get_db)):
    supplier = supplier_or_404(supplier_id, db)
    return document_statuses(supplier.documents, supplier.name)


@app.post(
    "/suppliers/{supplier_id}/documents",
    response_model=DocumentIntakeRead,
    status_code=201,
)
async def intake_supplier_document(
    supplier_id: int,
    document_type: str = Form(...),
    file: UploadFile = File(...),
    issued_date: date | None = Form(default=None),
    expires_at: date | None = Form(default=None),
    db: Session = Depends(get_db),
):
    supplier = supplier_or_404(supplier_id, db)
    try:
        normalized_type = validate_document_type(document_type)
        filename = safe_filename(file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        validate_content_type(file.content_type)
    except ValueError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc

    if normalized_type != "other_compliance_document" and any(
        document.document_type == normalized_type for document in supplier.documents
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "A document of this required type already exists. Document replacement and versioning "
                "are reserved for a later governed workflow."
            ),
        )

    content = await file.read(MAX_DOCUMENT_BYTES + 1)
    await file.close()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded document is empty.")
    if len(content) > MAX_DOCUMENT_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Document exceeds the {MAX_DOCUMENT_BYTES // (1024 * 1024)} MB demo limit.",
        )

    extraction = DeterministicTextExtractor().extract(filename, content)
    processing_status = {
        ExtractionStatus.EXTRACTED: DocumentProcessingStatus.COMPLETED.value,
        ExtractionStatus.FALLBACK_USED: DocumentProcessingStatus.NEEDS_REVIEW.value,
        ExtractionStatus.FAILED: DocumentProcessingStatus.FAILED.value,
    }[extraction.status]
    document = SupplierDocument(
        supplier=supplier,
        document_type=normalized_type,
        filename=filename,
        source=demo_source_uri(supplier.id, filename),
        issued_date=issued_date,
        expires_at=expires_at,
        extracted_text=extraction.text,
        extracted_supplier_name=None,
        processing_status=processing_status,
        extraction_status=extraction.status.value,
    )
    db.add(document)
    db.flush()
    evidence = add_document_evidence(document, supplier.id)
    if evidence:
        db.add(evidence)
        db.flush()

    db.add(
        AuditLog(
            actor_type="system",
            actor_id="demo-document-intake",
            action="supplier_document_uploaded",
            entity_type="supplier_document",
            entity_id=str(document.id),
            input_summary={
                "supplier_id": supplier.id,
                "document_type": normalized_type,
                "filename": filename,
                "content_type": file.content_type,
                "size_bytes": len(content),
            },
            output_summary={
                "extraction_status": extraction.status.value,
                "extraction_method": extraction.method,
                "evidence_id": evidence.id if evidence else None,
            },
        )
    )
    db.commit()
    db.refresh(document)
    return DocumentIntakeRead(
        document=document,
        evidence_id=evidence.id if evidence else None,
        extraction_message=extraction.message,
    )


@app.get("/suppliers/{supplier_id}/risk-report/latest/export")
def export_latest_risk_report(
    supplier_id: int,
    format: Literal["json", "markdown"] = "json",
    db: Session = Depends(get_db),
):
    supplier = supplier_or_404(supplier_id, db)
    report = latest_report_or_404(supplier_id, db)
    statuses = document_statuses(supplier.documents, supplier.name)
    payload = build_report_export(supplier, report, statuses)

    if format == "markdown":
        filename = export_filename(supplier.name, "md")
        return Response(
            content=build_markdown_export(jsonable_encoder(payload)),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    filename = export_filename(supplier.name, "json")
    return JSONResponse(
        content=jsonable_encoder(payload),
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
