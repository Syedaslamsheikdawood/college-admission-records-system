from fastapi import FastAPI

from src.routes import course_routes
from src.routes import auth_routes
from src.routes import grade_routes
from src.routes import application_routes

app = FastAPI(title="College Admission and Records System")

app.include_router(course_routes.router, tags=["courses"])
app.include_router(auth_routes.router, tags=["auth"])
app.include_router(grade_routes.router, tags=["grades"])
app.include_router(application_routes.router, tags=["applications"])


@app.get("/")
def root():
    return {"message": "College Admission and Records System API is running"}