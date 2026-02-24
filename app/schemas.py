from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field


class OnboardingIn(BaseModel):
    name: str
    email: EmailStr
    role: str = "operador"
    profile_mode: str
    segment: str
    simulation_mode: str = "simulacao_2026"


class TaxpayerIn(BaseModel):
    name: str
    doc_type: str
    doc_number: str
    regime: str
    segment: str
    uf: str = Field(min_length=2, max_length=2)
    city: str


class OperationIn(BaseModel):
    taxpayer_id: int
    description: str
    amount: float
    operation_date: date


class ContractIn(BaseModel):
    taxpayer_id: int
    operation_type: str
    party_a: str
    party_b: str
    value: float
    periodicity: str
    start_date: date
    end_date: date
    commission_pct: float = 0.0
    withholding_pct: float = 0.0
    city: str


class RunCalculationIn(BaseModel):
    taxpayer_id: int
    period: str
    scenario: str = "atual"
    rule_version: str | None = None


class ScenarioCompareIn(BaseModel):
    taxpayer_id: int
    period: str
    version_a: str
    version_b: str


class ClosePeriodIn(BaseModel):
    taxpayer_id: int
    period: str
    rule_version: str


class TaskIn(BaseModel):
    issue_id: int
    title: str
    owner: str
    due_date: date
    comment: str | None = None


class PublishRuleIn(BaseModel):
    version: str
    operation_type: str
    effective_from: date
    effective_to: date
    doc_required: str
    rate: float
    base_pct: float = 1.0


class GenericOut(BaseModel):
    ok: bool
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
