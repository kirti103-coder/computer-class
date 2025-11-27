from fastapi import FastAPI
from routers import router_students

app = FastAPI(title="School Computer Class Enrollment - V1")

# include the router
app.include_router(router_students.router)

@app.get("/")
def root():
    return {"message": "Welcome to School Enrollment API"}

