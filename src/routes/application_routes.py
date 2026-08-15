from fastapi import APIRouter, HTTPException, Depends, status

from src.config import applications_table, users_table
from src.models.applications import ApplicationCreate, ApplicationDecision, Application
from src.dependencies import get_current_user, get_current_hod

router = APIRouter()


@router.post("/applications", response_model=Application, status_code=status.HTTP_201_CREATED)
def submit_application(application: ApplicationCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can submit admission applications",
        )

    if current_user["department"] != "Unassigned":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already belong to a department",
        )

    application_id = f"{current_user['sub']}_{application.department.value}"

    # Prevent duplicate pending applications to the same department
    existing = applications_table.get_item(Key={"application_id": application_id})
    if "Item" in existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have an application to this department",
        )

    item = {
        "application_id": application_id,
        "student_username": current_user["sub"],
        "department": application.department.value,
        "statement": application.statement,
        "status": "pending",
    }
    applications_table.put_item(Item=item)
    return Application(**item)


@router.get("/applications/{application_id}", response_model=Application)
def view_application(application_id: str, current_user: dict = Depends(get_current_user)):
    result = applications_table.get_item(Key={"application_id": application_id})
    application = result.get("Item")
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")

    # Student can only view their own application; HOD can view any in their department
    if current_user["role"] == "student" and application["student_username"] != current_user["sub"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your application")
    if current_user["role"] == "hod" and application["department"] != current_user["department"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not in your department")

    return Application(**application)


@router.get("/department/applications", response_model=list[Application])
def list_department_applications(current_user: dict = Depends(get_current_hod)):
    response = applications_table.scan()
    department_applications = [
        item for item in response.get("Items", [])
        if item["department"] == current_user["department"]
    ]
    return department_applications


@router.patch("/applications/{application_id}/approve", response_model=Application)
def decide_application(
    application_id: str,
    decision: ApplicationDecision,
    current_user: dict = Depends(get_current_hod),
):
    result = applications_table.get_item(Key={"application_id": application_id})
    application = result.get("Item")
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")

    if application["department"] != current_user["department"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only decide on applications within your own department",
        )

    if application["status"] != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This application has already been decided",
        )

    application["status"] = "approved" if decision.approve else "rejected"
    applications_table.put_item(Item=application)

    # On approval, actually grant the student membership in the department
    if decision.approve:
        users_table.update_item(
            Key={"username": application["student_username"]},
            UpdateExpression="SET department = :dept",
            ExpressionAttributeValues={":dept": application["department"]},
        )

    return Application(**application)