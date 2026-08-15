from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jwt

from src.auth import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """
    Base dependency -- decodes the token and returns whoever is calling.
    Every route that requires login uses this (directly or indirectly).
    Returns a dict with: sub (username), role, department
    """
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired, please log in again",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        )

    return payload


def get_current_teacher(current_user: dict = Depends(get_current_user)) -> dict:
    """
    Requires the caller to be a teacher OR an hod
    (an hod can do anything a teacher can, plus more).
    """
    if current_user["role"] not in ("teacher", "hod"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Teacher or HOD access required",
        )
    return current_user


def get_current_hod(current_user: dict = Depends(get_current_user)) -> dict:
    """
    Requires the caller to be an hod. Nothing below hod is allowed here.
    """
    if current_user["role"] != "hod":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="HOD access required",
        )
    return current_user