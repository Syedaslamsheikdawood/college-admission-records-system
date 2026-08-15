from fastapi import APIRouter, HTTPException, Depends, status
from boto3.dynamodb.conditions import Key

from src.config import courses_table, users_table, enrollments_table
from src.models.courses import CourseCreate, Course, EnrollmentOut
from src.dependencies import get_current_user, get_current_teacher, get_current_hod

router = APIRouter()


@router.post("/courses", response_model=Course, status_code=status.HTTP_201_CREATED)
def create_course(course: CourseCreate, current_user: dict = Depends(get_current_hod)):
    # HOD can only create courses in their own department
    if course.department.value != current_user["department"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only create courses in your own department",
        )

    # Course ID must be unique
    existing = courses_table.get_item(Key={"course_id": course.course_id})
    if "Item" in existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A course with this course_id already exists",
        )

    # Assigned teacher must exist, be a teacher, and be in the same department
    teacher_lookup = users_table.get_item(Key={"username": course.teacher_username})
    teacher = teacher_lookup.get("Item")
    if not teacher or teacher["role"] != "teacher":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="teacher_username must belong to an existing teacher",
        )
    if teacher["department"] != course.department.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Teacher must be in the same department as the course",
        )

    courses_table.put_item(
        Item={
            "course_id": course.course_id,
            "course_name": course.course_name,
            "department": course.department.value,
            "teacher_username": course.teacher_username,
        }
    )
    return course


@router.get("/courses", response_model=list[Course])
def list_department_courses(current_user: dict = Depends(get_current_hod)):
    response = courses_table.scan()
    department_courses = [
        item for item in response.get("Items", [])
        if item["department"] == current_user["department"]
    ]
    return department_courses


@router.get("/courses/my-courses", response_model=list[Course])
def list_my_courses(current_user: dict = Depends(get_current_teacher)):
    response = courses_table.scan()
    my_courses = [
        item for item in response.get("Items", [])
        if item["teacher_username"] == current_user["sub"]
    ]
    return my_courses


@router.post("/courses/{course_id}/enroll", response_model=EnrollmentOut, status_code=status.HTTP_201_CREATED)
def enroll_in_course(course_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can enroll in courses",
        )

    course_lookup = courses_table.get_item(Key={"course_id": course_id})
    course = course_lookup.get("Item")
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    if course["department"] != current_user["department"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only enroll in courses in your own department",
        )

    enrollments_table.put_item(
        Item={"course_id": course_id, "student_username": current_user["sub"]}
    )
    return EnrollmentOut(course_id=course_id, student_username=current_user["sub"])


@router.delete("/courses/{course_id}/enroll", status_code=status.HTTP_204_NO_CONTENT)
def drop_course(course_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can drop courses",
        )

    enrollments_table.delete_item(
        Key={"course_id": course_id, "student_username": current_user["sub"]}
    )
    return None


@router.get("/courses/{course_id}/students", response_model=list[EnrollmentOut])
def view_course_roster(course_id: str, current_user: dict = Depends(get_current_teacher)):
    course_lookup = courses_table.get_item(Key={"course_id": course_id})
    course = course_lookup.get("Item")
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    # Teacher can only view rosters for courses they teach
    if current_user["role"] == "teacher" and course["teacher_username"] != current_user["sub"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view the roster for your own courses",
        )

    # HOD can only view rosters within their own department
    if current_user["role"] == "hod" and course["department"] != current_user["department"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view rosters within your own department",
        )

    response = enrollments_table.query(
        KeyConditionExpression=Key("course_id").eq(course_id)
    )
    return response.get("Items", [])