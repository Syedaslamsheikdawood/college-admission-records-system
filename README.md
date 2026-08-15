# College Admission and Records System

A FastAPI backend for managing college admissions, courses, enrollments, applications, and grades, built with role-based access control (RBAC) and backed by AWS DynamoDB. Developed as a hands-on training project during my time at Jozuna Data Services, to strengthen backend development and AWS skills alongside my data engineering work.

## Overview

The system supports three user roles — **Student**, **Teacher**, and **HOD (Head of Department)** — across four fixed departments (Computer Science, Mechanical Engineering, Electrical Engineering, Civil Engineering), with exactly one HOD allowed per department.

Students sign up without a department, apply to the department they want, and are granted membership only once an HOD approves their application. From there they can enroll in courses, and teachers/HODs can record and manage their grades.

## Tech Stack

- **FastAPI** – REST API framework
- **AWS DynamoDB** – NoSQL data store (via boto3), on-demand billing (`PAY_PER_REQUEST`)
- **JWT (PyJWT)** – authentication and role/department-aware session tokens
- **Passlib + bcrypt** – password hashing
- **Pydantic** – request/response validation
- **Python 3**

## Features

- **Authentication** – signup, login (OAuth2 password flow), and `/me` for the current user's profile
- **Role-Based Access Control** – a chained dependency system (`get_current_user` → `get_current_teacher` → `get_current_hod`) enforces role checks at the route level, plus a shared `check_teacher_or_hod_scope` helper for department/ownership checks used across Courses and Grades
- **One HOD per Department** – enforced at signup
- **Applications & Approval Workflow** – students apply to a department with a short statement; HODs approve or reject; approval grants the student actual department membership
- **Course Management** – HODs create courses within their own department and assign a teacher; teachers view the courses they teach
- **Enrollment** – students self-enroll or drop courses within their own department; teachers/HODs view course rosters
- **Grades** – teachers submit and update grades for students enrolled in their courses (score 0–100, validated); students view their own grades; HODs view grades department-wide
- **DynamoDB float handling** – scores are converted via `Decimal(str(score))` before writing, since DynamoDB does not accept native Python floats

## Project Structure

```
DynamoDB_Works/
├── src/
│   ├── models/
│   │   ├── applications.py      # ApplicationCreate, ApplicationDecision, Application
│   │   ├── courses.py           # CourseCreate, Course, EnrollmentOut
│   │   ├── grades.py            # GradeCreate, GradeUpdate, Grade
│   │   └── users.py             # UserSignup, UserLogin, UserOut, Role, Department enums
│   └── routes/
│       ├── application_routes.py
│       ├── auth_routes.py
│       ├── course_routes.py
│       └── grade_routes.py
├── auth.py                      # Password hashing (bcrypt) and JWT creation/verification
├── config.py                    # DynamoDB table references and JWT settings
├── create_tables.py             # DynamoDB table creation script
├── dependencies.py              # RBAC dependency chain + shared permission helper
├── main.py                      # FastAPI app entrypoint
└── requirements.txt
```

## Setup and Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Syedaslamsheikdawood/college-admission-records-system.git
   cd college-admission-records-system
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # macOS/Linux
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure AWS credentials**
   Ensure your AWS CLI is configured (`aws configure`) with access to DynamoDB in `us-east-1`. boto3 picks up local credentials automatically — no keys are hardcoded in the project.

5. **Create the DynamoDB tables**
   ```bash
   python create_tables.py
   ```
   This creates `College_Users`, `College_Applications`, `College_Courses`, `College_Grades`, and `College_Enrollments` (skipping any that already exist).

6. **Run the application**
   Run this from the project root (the folder containing `src/`, not from inside `src/` itself):
   ```bash
   uvicorn src.main:app --reload
   ```

7. **Access the API**
   - App: `http://127.0.0.1:8000`
   - Interactive docs (Swagger UI): `http://127.0.0.1:8000/docs`

## API Endpoints

### Auth (`/`)
| Method | Path | Access | Description |
|---|---|---|---|
| POST | `/signup` | Public | Register as student, teacher, or hod. Teachers/HODs must pick a real department; students start Unassigned. Enforces one HOD per department. |
| POST | `/login` | Public | OAuth2 password login, returns a JWT bearer token |
| GET | `/me` | Any logged-in user | Returns the current user's username, role, and department |

### Applications
| Method | Path | Access | Description |
|---|---|---|---|
| POST | `/applications` | Student | Submit an application to a department (student must be Unassigned) |
| GET | `/applications/{application_id}` | Owner student or HOD of that department | View a single application |
| GET | `/department/applications` | HOD | List all applications for the HOD's department |
| PATCH | `/applications/{application_id}/approve` | HOD | Approve or reject a pending application; approval assigns the student's department |

### Courses & Enrollment
| Method | Path | Access | Description |
|---|---|---|---|
| POST | `/courses` | HOD | Create a course in the HOD's own department, assigning an existing teacher in that department |
| GET | `/courses` | HOD | List courses in the HOD's department |
| GET | `/courses/my-courses` | Teacher | List courses taught by the current teacher |
| POST | `/courses/{course_id}/enroll` | Student | Self-enroll in a course within the student's own department |
| DELETE | `/courses/{course_id}/enroll` | Student | Drop a course |
| GET | `/courses/{course_id}/students` | Teacher (own course) or HOD (own department) | View the enrollment roster for a course |

### Grades
| Method | Path | Access | Description |
|---|---|---|---|
| POST | `/grades` | Teacher | Submit a grade (0–100) for a student enrolled in the teacher's course |
| PATCH | `/grades/{grade_id}` | Teacher (own course) or HOD (own department) | Update an existing grade |
| GET | `/my-grades` | Student | View the current student's own grades |
| GET | `/department/grades` | HOD | View all grades within the HOD's department |
| GET | `/courses/{course_id}/grades` | Teacher (own course) or HOD (own department) | View all grades for a specific course |

Full interactive documentation is available via Swagger UI once the app is running.

## Notes

This project was built as a hands-on training exercise to apply FastAPI, DynamoDB, and role-based access control patterns in a realistic academic-records scenario, alongside my primary data engineering responsibilities at Jozuna.
