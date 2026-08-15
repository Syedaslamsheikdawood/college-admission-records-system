from decimal import Decimal
from fastapi import APIRouter, HTTPException, Depends, status

from src.config import grades_table, courses_table, enrollments_table
from src.models.grades import GradeCreate, GradeUpdate, Grade
from src.dependencies import get_current_user, get_current_teacher, get_current_hod

router = APIRouter()


def _get_course_or_404(course_id: str):
    result = courses_table.get_item(Key={"course_id": course_id})
    course = result.get("Item")
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    return course


@router.post("/grades", response_model=Grade, status_code=status.HTTP_201_CREATED)
def submit_grade(grade: GradeCreate, current_user: dict = Depends(get_current_teacher)):
    course = _get_course_or_404(grade.course_id)

    # Teacher can only grade their own course; HOD can grade any course in their department
    if current_user["role"] == "teacher" and course["teacher_username"] != current_user["sub"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only submit grades for your own courses",
        )
    if current_user["role"] == "hod" and course["department"] != current_user["department"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only submit grades within your own department",
        )

    # Student must actually be enrolled in the course
    enrollment = enrollments_table.get_item(
        Key={"course_id": grade.course_id, "student_username": grade.student_username}
    )
    if "Item" not in enrollment:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Student is not enrolled in this course",
        )

    grade_id = f"{grade.course_id}_{grade.student_username}"
    item = {
        "grade_id": grade_id,
        "course_id": grade.course_id,
        "student_username": grade.student_username,
        "teacher_username": course["teacher_username"],
        "department": course["department"],
        "score": Decimal(str(grade.score)),
    }
    grades_table.put_item(Item=item)
    return Grade(**item)


@router.patch("/grades/{grade_id}", response_model=Grade)
def update_grade(grade_id: str, update: GradeUpdate, current_user: dict = Depends(get_current_teacher)):
    result = grades_table.get_item(Key={"grade_id": grade_id})
    existing = result.get("Item")
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grade not found")

    if current_user["role"] == "teacher" and existing["teacher_username"] != current_user["sub"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update grades for your own courses",
        )
    if current_user["role"] == "hod" and existing["department"] != current_user["department"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update grades within your own department",
        )

    existing["score"] = Decimal(str(update.score))
    grades_table.put_item(Item=existing)
    return Grade(**existing)


@router.get("/my-grades", response_model=list[Grade])
def view_my_grades(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can view their own grades this way",
        )

    response = grades_table.scan()
    my_grades = [
        item for item in response.get("Items", [])
        if item["student_username"] == current_user["sub"]
    ]
    return my_grades


@router.get("/department/grades", response_model=list[Grade])
def view_department_grades(current_user: dict = Depends(get_current_hod)):
    response = grades_table.scan()
    department_grades = [
        item for item in response.get("Items", [])
        if item["department"] == current_user["department"]
    ]
    return department_grades


@router.get("/courses/{course_id}/grades", response_model=list[Grade])
def view_course_grades(course_id: str, current_user: dict = Depends(get_current_teacher)):
    course = _get_course_or_404(course_id)

    # Teacher can only view grades for their own course
    if current_user["role"] == "teacher" and course["teacher_username"] != current_user["sub"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view grades for your own courses",
        )
    # HOD can only view grades within their own department
    if current_user["role"] == "hod" and course["department"] != current_user["department"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view grades within your own department",
        )

    response = grades_table.scan()
    course_grades = [
        item for item in response.get("Items", [])
        if item["course_id"] == course_id
    ]
    return course_grades