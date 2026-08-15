from pydantic import BaseModel
from src.models.users import Department


class ApplicationCreate(BaseModel):
    department: Department
    statement: str  # short one-line reason, e.g. "Interested in software engineering"


class ApplicationDecision(BaseModel):
    approve: bool  # true = approve, false = reject


class Application(BaseModel):
    application_id: str
    student_username: str
    department: Department
    statement: str
    status: str  # "pending" / "approved" / "rejected"