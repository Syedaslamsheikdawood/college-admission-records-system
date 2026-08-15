from pydantic import BaseModel
from enum import Enum


class Role(str, Enum):
    student = "student"
    teacher = "teacher"
    hod = "hod"


class Department(str, Enum):
    unassigned = "Unassigned"
    computer_science = "Computer Science"
    mechanical_engineering = "Mechanical Engineering"
    electrical_engineering = "Electrical Engineering"
    civil_engineering = "Civil Engineering"


class UserSignup(BaseModel):
    username: str
    password: str
    role: Role
    department: Department = Department.unassigned


class UserLogin(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    username: str
    role: Role
    department: Department