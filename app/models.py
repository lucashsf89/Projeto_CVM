from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func

from .db import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, nullable=False)
    role = Column(String(40), nullable=False, default="operador")


class Onboarding(Base):
    __tablename__ = "onboarding"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    profile_mode = Column(String(30), nullable=False)
    segment = Column(String(40), nullable=False)
    simulation_mode = Column(String(30), nullable=False, default="simulacao_2026")
    completed_at = Column(DateTime(timezone=True), server_default=func.now())


class Taxpayer(Base):
    __tablename__ = "taxpayers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(180), nullable=False)
    doc_type = Column(String(10), nullable=False)
    doc_number = Column(String(20), nullable=False)
    regime = Column(String(40), nullable=False)
    segment = Column(String(40), nullable=False)
    uf = Column(String(2), nullable=False)
    city = Column(String(120), nullable=False)
    status = Column(String(30), nullable=False, default="ativo")


class Operation(Base):
    __tablename__ = "operations"
    id = Column(Integer, primary_key=True, index=True)
    taxpayer_id = Column(Integer, ForeignKey("taxpayers.id"), nullable=False)
    operation_type = Column(String(40), nullable=False)
    description = Column(Text, nullable=False)
    amount = Column(Float, nullable=False)
    operation_date = Column(Date, nullable=False)
    classification_confidence = Column(Float, nullable=False, default=0.0)
    document_type = Column(String(30), nullable=False, default="pendente")
    status = Column(String(30), nullable=False, default="novo")


class Contract(Base):
    __tablename__ = "contracts"
    id = Column(Integer, primary_key=True, index=True)
    taxpayer_id = Column(Integer, ForeignKey("taxpayers.id"), nullable=False)
    operation_type = Column(String(40), nullable=False)
    party_a = Column(String(180), nullable=False)
    party_b = Column(String(180), nullable=False)
    value = Column(Float, nullable=False)
    periodicity = Column(String(30), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    commission_pct = Column(Float, nullable=False, default=0.0)
    withholding_pct = Column(Float, nullable=False, default=0.0)
    city = Column(String(120), nullable=False)
    status = Column(String(30), nullable=False, default="ativo")


class TaxRule(Base):
    __tablename__ = "tax_rules"
    id = Column(Integer, primary_key=True, index=True)
    version = Column(String(20), nullable=False)
    operation_type = Column(String(40), nullable=False)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=False)
    doc_required = Column(String(30), nullable=False)
    rate = Column(Float, nullable=False)
    base_pct = Column(Float, nullable=False, default=1.0)
    rounding = Column(String(10), nullable=False, default="HALF_UP")
    active = Column(Boolean, nullable=False, default=True)
    is_draft = Column(Boolean, nullable=False, default=False)


class Calculation(Base):
    __tablename__ = "calculations"
    id = Column(Integer, primary_key=True, index=True)
    taxpayer_id = Column(Integer, ForeignKey("taxpayers.id"), nullable=False)
    period = Column(String(7), nullable=False)
    operation_id = Column(Integer, ForeignKey("operations.id"), nullable=False)
    rule_version = Column(String(20), nullable=False)
    tax_base = Column(Float, nullable=False)
    tax_rate = Column(Float, nullable=False)
    tax_due = Column(Float, nullable=False)
    scenario = Column(String(30), nullable=False, default="atual")
    explanation = Column(Text, nullable=False)


class ValidationIssue(Base):
    __tablename__ = "validation_issues"
    id = Column(Integer, primary_key=True, index=True)
    taxpayer_id = Column(Integer, ForeignKey("taxpayers.id"), nullable=False)
    period = Column(String(7), nullable=False)
    severity = Column(String(20), nullable=False)
    code = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    resolved = Column(Boolean, nullable=False, default=False)


class ImportJob(Base):
    __tablename__ = "import_jobs"
    id = Column(Integer, primary_key=True, index=True)
    taxpayer_id = Column(Integer, ForeignKey("taxpayers.id"), nullable=False)
    source_type = Column(String(20), nullable=False)
    total_rows = Column(Integer, nullable=False)
    error_rows = Column(Integer, nullable=False, default=0)
    status = Column(String(20), nullable=False)
    error_report_json = Column(Text, nullable=False, default="[]")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(Integer, ForeignKey("validation_issues.id"), nullable=False)
    title = Column(String(180), nullable=False)
    owner = Column(String(120), nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(String(20), nullable=False, default="aberta")
    comment = Column(Text, nullable=True)


class PeriodClose(Base):
    __tablename__ = "period_closes"
    id = Column(Integer, primary_key=True, index=True)
    taxpayer_id = Column(Integer, ForeignKey("taxpayers.id"), nullable=False)
    period = Column(String(7), nullable=False)
    status = Column(String(20), nullable=False, default="rascunho")
    rule_version = Column(String(20), nullable=False)
    protocol = Column(String(50), nullable=False)
    snapshot_json = Column(Text, nullable=False)
    closed_at = Column(DateTime(timezone=True), server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String(120), nullable=False)
    action = Column(String(60), nullable=False)
    entity = Column(String(60), nullable=False)
    entity_id = Column(String(60), nullable=False)
    payload_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
