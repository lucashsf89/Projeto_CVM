import csv
import io
import json
from datetime import date, datetime

from fastapi import Depends, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from .models import (
    AuditLog,
    Calculation,
    Contract,
    ImportJob,
    Onboarding,
    Operation,
    PeriodClose,
    Task,
    TaxRule,
    Taxpayer,
    User,
    ValidationIssue,
)
from .schemas import (
    ClosePeriodIn,
    ContractIn,
    OnboardingIn,
    OperationIn,
    PublishRuleIn,
    RunCalculationIn,
    ScenarioCompareIn,
    TaskIn,
    TaxpayerIn,
)
from .services.rules_engine import suggest_operation_type
from .services.seed import json_dumps, parse_csv_content, seed_data
from .services.simulation import run_calculation

app = FastAPI(title="FiscalAI MVP", version="0.1.0")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


def audit(db: Session, actor: str, action: str, entity: str, entity_id: str, payload: dict):
    db.add(
        AuditLog(
            actor=actor,
            action=action,
            entity=entity,
            entity_id=entity_id,
            payload_json=json.dumps(payload, ensure_ascii=True),
        )
    )


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    try:
        seed_data(db)
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok", "date": datetime.utcnow().isoformat()}


@app.get("/", response_class=HTMLResponse)
def landing(request: Request):
    return templates.TemplateResponse("landing.html", {"request": request})


@app.get("/app", response_class=HTMLResponse)
def app_home(request: Request, db: Session = Depends(get_db)):
    taxpayers = db.query(Taxpayer).all()
    open_issues = db.query(ValidationIssue).filter(ValidationIssue.resolved.is_(False)).count()
    pending_docs = db.query(Operation).filter(Operation.document_type == "pendente").count()
    cards = [
        {"title": "Contribuintes", "value": len(taxpayers), "subtitle": "cadastros ativos"},
        {"title": "Pendencias", "value": open_issues, "subtitle": "fila de excecoes"},
        {"title": "Docs pendentes", "value": pending_docs, "subtitle": "prontos para qualificacao"},
    ]
    journey = [
        "Acesso e onboarding",
        "Cadastro do contribuinte",
        "Mapeamento de operacoes",
        "Importacao de dados",
        "Qualificacao documental",
        "Cadastro de contratos",
        "Motor de regras",
        "Validacao de consistencia",
        "Simulacao de cenarios",
        "Fechamento de periodo",
        "Memoria de calculo",
        "Exportacao e integracao",
        "Dashboard diario",
        "Gestao de tarefas",
        "Auditoria e governanca",
        "Mudancas regulatorias",
    ]
    return templates.TemplateResponse(
        "app/dashboard.html",
        {"request": request, "cards": cards, "taxpayers": taxpayers, "journey": journey, "today": date.today().isoformat()},
    )


@app.post("/api/onboarding")
def create_onboarding(payload: OnboardingIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        user = User(name=payload.name, email=payload.email, role=payload.role)
        db.add(user)
        db.flush()
    onboard = Onboarding(
        user_id=user.id,
        profile_mode=payload.profile_mode,
        segment=payload.segment,
        simulation_mode=payload.simulation_mode,
    )
    db.add(onboard)
    db.flush()
    audit(db, user.email, "onboarding_completed", "onboarding", str(onboard.id), payload.model_dump())
    db.commit()
    return {"ok": True, "user_id": user.id, "onboarding_id": onboard.id}


@app.post("/api/taxpayers")
def create_taxpayer(payload: TaxpayerIn, db: Session = Depends(get_db)):
    taxpayer = Taxpayer(**payload.model_dump())
    db.add(taxpayer)
    db.flush()
    audit(db, "system", "taxpayer_created", "taxpayer", str(taxpayer.id), payload.model_dump())
    db.commit()
    return {"ok": True, "taxpayer_id": taxpayer.id}


@app.post("/api/operations/classify")
def classify_operation(payload: OperationIn, db: Session = Depends(get_db)):
    op_type, confidence = suggest_operation_type(payload.description)
    op = Operation(
        taxpayer_id=payload.taxpayer_id,
        operation_type=op_type,
        description=payload.description,
        amount=payload.amount,
        operation_date=payload.operation_date,
        classification_confidence=confidence,
        document_type="pendente",
        status="classificada",
    )
    db.add(op)
    db.flush()
    audit(db, "system", "operation_classified", "operation", str(op.id), {"operation_type": op_type, "confidence": confidence})
    db.commit()
    return {"ok": True, "operation_id": op.id, "operation_type": op_type, "confidence": confidence}


@app.post("/api/import/upload")
async def import_upload(taxpayer_id: int = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = (await file.read()).decode("utf-8")
    rows, errors = parse_csv_content(content)
    for row in rows:
        op_type, confidence = suggest_operation_type(row["description"])
        db.add(
            Operation(
                taxpayer_id=taxpayer_id,
                operation_type=op_type,
                description=row["description"],
                amount=row["amount"],
                operation_date=row["operation_date"],
                classification_confidence=confidence,
                document_type="pendente",
                status="importada",
            )
        )
    job = ImportJob(
        taxpayer_id=taxpayer_id,
        source_type="csv",
        total_rows=len(rows) + len(errors),
        error_rows=len(errors),
        status="concluido_com_erros" if errors else "concluido",
        error_report_json=json_dumps(errors),
    )
    db.add(job)
    db.flush()
    audit(db, "system", "import_processed", "import_job", str(job.id), {"total": job.total_rows, "errors": len(errors)})
    db.commit()
    return {"job_id": job.id, "total_rows": job.total_rows, "error_rows": job.error_rows, "status": job.status, "errors": errors}


@app.post("/api/contracts")
def create_contract(payload: ContractIn, db: Session = Depends(get_db)):
    contract = Contract(**payload.model_dump())
    db.add(contract)
    db.flush()
    audit(db, "system", "contract_created", "contract", str(contract.id), payload.model_dump(mode="json"))
    db.commit()
    return {"ok": True, "contract_id": contract.id}


@app.post("/api/calculate/run")
def api_calculate(payload: RunCalculationIn, db: Session = Depends(get_db)):
    result = run_calculation(
        db,
        taxpayer_id=payload.taxpayer_id,
        period=payload.period,
        scenario=payload.scenario,
        rule_version=payload.rule_version,
    )
    audit(db, "system", "period_calculated", "calculation", payload.period, result)
    db.commit()
    return result


@app.get("/api/issues/{taxpayer_id}/{period}")
def list_issues(taxpayer_id: int, period: str, db: Session = Depends(get_db)):
    issues = (
        db.query(ValidationIssue)
        .filter(ValidationIssue.taxpayer_id == taxpayer_id, ValidationIssue.period == period)
        .order_by(ValidationIssue.severity.asc())
        .all()
    )
    return [{"id": i.id, "severity": i.severity, "code": i.code, "message": i.message, "resolved": i.resolved} for i in issues]


@app.post("/api/scenarios/compare")
def compare_scenarios(payload: ScenarioCompareIn, db: Session = Depends(get_db)):
    a = run_calculation(db, payload.taxpayer_id, payload.period, scenario="A", rule_version=payload.version_a)
    b = run_calculation(db, payload.taxpayer_id, payload.period, scenario="B", rule_version=payload.version_b)
    delta = round(b["total_due"] - a["total_due"], 2)
    pct = round((delta / a["total_due"] * 100.0), 2) if a["total_due"] else 0.0
    result = {"scenario_a": a, "scenario_b": b, "delta": delta, "delta_pct": pct, "why": f"Comparacao {payload.version_a} vs {payload.version_b}"}
    audit(db, "system", "scenario_compared", "scenario", payload.period, result)
    db.commit()
    return result


@app.post("/api/close-period")
def close_period(payload: ClosePeriodIn, db: Session = Depends(get_db)):
    summary = run_calculation(db, payload.taxpayer_id, payload.period, scenario="fechamento", rule_version=payload.rule_version)
    protocol = f"FISCAL-{payload.period.replace('-', '')}-{payload.taxpayer_id}"
    close = PeriodClose(
        taxpayer_id=payload.taxpayer_id,
        period=payload.period,
        status="fechado",
        rule_version=payload.rule_version,
        protocol=protocol,
        snapshot_json=json.dumps(summary, ensure_ascii=True),
    )
    db.add(close)
    audit(db, "system", "period_closed", "period", payload.period, {"protocol": protocol, "summary": summary})
    db.commit()
    return {"ok": True, "protocol": protocol, "summary": summary}


@app.get("/api/memory/{taxpayer_id}/{period}")
def memory(taxpayer_id: int, period: str, db: Session = Depends(get_db)):
    rows = db.query(Calculation).filter(Calculation.taxpayer_id == taxpayer_id, Calculation.period == period).all()
    consolidated = round(sum(r.tax_due for r in rows), 2)
    return {
        "taxpayer_id": taxpayer_id,
        "period": period,
        "consolidated": consolidated,
        "items": [
            {
                "operation_id": r.operation_id,
                "rule_version": r.rule_version,
                "tax_base": r.tax_base,
                "tax_rate": r.tax_rate,
                "tax_due": r.tax_due,
                "explanation": r.explanation,
            }
            for r in rows
        ],
    }


@app.get("/api/export/{taxpayer_id}/{period}.csv")
def export_csv(taxpayer_id: int, period: str, db: Session = Depends(get_db)):
    rows = db.query(Calculation).filter(Calculation.taxpayer_id == taxpayer_id, Calculation.period == period).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["operation_id", "rule_version", "tax_base", "tax_rate", "tax_due", "scenario"])
    for r in rows:
        writer.writerow([r.operation_id, r.rule_version, r.tax_base, r.tax_rate, r.tax_due, r.scenario])
    filename = f"apuracao_{period}.csv"
    headers = {"Content-Disposition": f"attachment; filename={filename}"}
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv", headers=headers)


@app.post("/api/tasks")
def create_task(payload: TaskIn, db: Session = Depends(get_db)):
    task = Task(**payload.model_dump())
    db.add(task)
    db.flush()
    audit(db, "system", "task_created", "task", str(task.id), payload.model_dump(mode="json"))
    db.commit()
    return {"ok": True, "task_id": task.id}


@app.get("/api/audit")
def list_audit(db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(50).all()
    return [
        {
            "at": l.created_at.isoformat() if l.created_at else None,
            "actor": l.actor,
            "action": l.action,
            "entity": l.entity,
            "entity_id": l.entity_id,
            "payload": json.loads(l.payload_json),
        }
        for l in logs
    ]


@app.post("/api/rules/publish")
def publish_rule(payload: PublishRuleIn, db: Session = Depends(get_db)):
    rule = TaxRule(
        version=payload.version,
        operation_type=payload.operation_type,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
        doc_required=payload.doc_required,
        rate=payload.rate,
        base_pct=payload.base_pct,
        active=True,
        is_draft=False,
    )
    db.add(rule)
    db.flush()
    audit(db, "system", "rule_published", "tax_rule", str(rule.id), payload.model_dump(mode="json"))
    db.commit()
    return {"ok": True, "rule_id": rule.id}


@app.get("/api/taxpayers")
def list_taxpayers(db: Session = Depends(get_db)):
    rows = db.query(Taxpayer).all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "doc": f"{t.doc_type} {t.doc_number}",
            "segment": t.segment,
            "location": f"{t.city}/{t.uf}",
            "status": t.status,
        }
        for t in rows
    ]


@app.get("/api/operations/{taxpayer_id}")
def list_operations(taxpayer_id: int, db: Session = Depends(get_db)):
    rows = db.query(Operation).filter(Operation.taxpayer_id == taxpayer_id).order_by(Operation.operation_date.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "type": r.operation_type,
            "description": r.description,
            "amount": r.amount,
            "date": r.operation_date.isoformat(),
            "confidence": r.classification_confidence,
            "document": r.document_type,
        }
        for r in rows
    ]
