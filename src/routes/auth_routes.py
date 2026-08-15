from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from src.config import users_table
from src.models.users import UserSignup, UserLogin, UserOut
from src.auth import hash_password, verify_password, create_access_token
from src.dependencies import get_current_user

router = APIRouter()


@router.post("/signup", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def signup(user: UserSignup):
    # 1. Check username isn't already taken
    existing = users_table.get_item(Key={"username": user.username})
    if "Item" in existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
        )

        # 2. Teachers and HODs must pick a real department; students start Unassigned
        # and get one only after their application is approved
        if user.role in ("teacher", "hod") and user.department == Department.unassigned:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Teachers and HODs must specify a department at signup",
            )
        if user.role == "student" and user.department != Department.unassigned:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Students should not set a department at signup — apply after signing up instead",
            )

    # 3. If signing up as hod, enforce one HOD per department
    if user.role == "hod":
        response = users_table.scan()
        existing_hods = [
            item for item in response.get("Items", [])
            if item.get("role") == "hod" and item.get("department") == user.department.value
        ]
        if existing_hods:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{user.department.value} already has an HOD",
            )

    # 4. Hash password and store the user
    hashed = hash_password(user.password)
    users_table.put_item(
        Item={
            "username": user.username,
            "hashed_password": hashed,
            "role": user.role.value,
            "department": user.department.value,
        }
    )

    return UserOut(username=user.username, role=user.role, department=user.department)


@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    response = users_table.get_item(Key={"username": form_data.username})
    user = response.get("Item")

    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )

    token = create_access_token(
        username=user["username"],
        role=user["role"],
        department=user["department"],
    )
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: dict = Depends(get_current_user)):
    return UserOut(
        username=current_user["sub"],
        role=current_user["role"],
        department=current_user["department"],
    )