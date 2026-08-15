from pydantic import BaseModel
from src.models.users import Department


class CourseCreate(BaseModel):
    course_id: str          # e.g. "CS101"
    course_name: str        # e.g. "Data Structures"
    department: Department
    teacher_username: str   # HOD assigns which teacher teaches this course


class Course(BaseModel):
    course_id: str
    course_name: str
    department: Department
    teacher_username: str


class EnrollmentOut(BaseModel):
    course_id: str
    student_username: str