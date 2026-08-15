from pydantic import BaseModel, Field


class GradeCreate(BaseModel):
    course_id: str
    student_username: str
    score: float = Field(ge=0, le=100)  # 0-100 scale


class GradeUpdate(BaseModel):
    score: float = Field(ge=0, le=100)


class Grade(BaseModel):
    grade_id: str
    course_id: str
    student_username: str
    teacher_username: str
    department: str
    score: float