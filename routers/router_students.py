from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from typing import List, Optional
from bson import ObjectId

from database import students_collection, fs
from models import StudentCreate, StudentUpdate
from schema import student_helper

router = APIRouter(prefix="/students", tags=["students"])


# ---------------- CREATE (POST) with file uploads ----------------
@router.post("/", response_model=dict)
def create_student(
    name: str = Form(...),
    age: int = Form(...),
    computer_marks_percent: float = Form(...),
    email: Optional[str] = Form(None),
    marksheet: UploadFile = File(...),
    idproof: UploadFile = File(...),
):
    # Validate input via Pydantic model
    student = StudentCreate(
        name=name,
        age=age,
        computer_marks_percent=computer_marks_percent,
        email=email,
    )

    # Validate file types (marksheet must be PDF; idproof allow pdf or images)
    if marksheet.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Marksheet must be a PDF")

    # Accept idproof as PDF or image types
    allowed_id_types = {"application/pdf", "image/jpeg", "image/png"}
    if idproof.content_type not in allowed_id_types:
        raise HTTPException(status_code=400, detail="ID proof must be PDF or JPG/PNG")

    # Save files to GridFS
    marksheet_id = fs.put(marksheet.file.read(), filename=marksheet.filename, contentType=marksheet.content_type)
    idproof_id = fs.put(idproof.file.read(), filename=idproof.filename, contentType=idproof.content_type)

    payload = student.dict()
    payload.update({
        "marksheet_file_id": marksheet_id,
        "idproof_file_id": idproof_id,
    })

    result = students_collection.insert_one(payload)
    created = students_collection.find_one({"_id": result.inserted_id})

    return {"id": str(result.inserted_id), "student": student_helper(created)}


# ---------------- LIST (GET) ----------------
@router.get("/", response_model=List[dict])
def list_students():
    docs = students_collection.find()
    return [student_helper(d) for d in docs]


# ---------------- GET ONE (GET) ----------------
@router.get("/{student_id}", response_model=dict)
def get_student(student_id: str):
    if not ObjectId.is_valid(student_id):
        raise HTTPException(status_code=400, detail="Invalid student id")

    doc = students_collection.find_one({"_id": ObjectId(student_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Student not found")

    return student_helper(doc)


# ---------------- UPDATE FULL (PUT) - JSON body (no files) ----------------
@router.put("/{student_id}", response_model=dict)
def update_student(student_id: str, student: StudentCreate):
    if not ObjectId.is_valid(student_id):
        raise HTTPException(status_code=400, detail="Invalid student id")

    # full replace (except files) — keep file ids as they are if exist
    existing = students_collection.find_one({"_id": ObjectId(student_id)})
    if not existing:
        raise HTTPException(status_code=404, detail="Student not found")

    payload = student.dict()
    # keep existing file ids
    payload["marksheet_file_id"] = existing.get("marksheet_file_id")
    payload["idproof_file_id"] = existing.get("idproof_file_id")

    result = students_collection.replace_one({"_id": ObjectId(student_id)}, payload)
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Student not found")

    updated = students_collection.find_one({"_id": ObjectId(student_id)})
    return student_helper(updated)


# ---------------- PATCH (partial update) ----------------
@router.patch("/{student_id}", response_model=dict)
def patch_student(student_id: str, student: StudentUpdate):
    if not ObjectId.is_valid(student_id):
        raise HTTPException(status_code=400, detail="Invalid student id")

    update_data = {k: v for k, v in student.dict().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    result = students_collection.update_one({"_id": ObjectId(student_id)}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Student not found")

    updated = students_collection.find_one({"_id": ObjectId(student_id)})
    return student_helper(updated)


# ---------------- DELETE STUDENT ----------------
@router.delete("/{student_id}", response_model=dict)
def delete_student(student_id: str):
    if not ObjectId.is_valid(student_id):
        raise HTTPException(status_code=400, detail="Invalid student id")

    doc = students_collection.find_one_and_delete({"_id": ObjectId(student_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Student not found")

    # delete files from GridFS if present
    if doc.get("marksheet_file_id"):
        try:
            fs.delete(doc["marksheet_file_id"])
        except Exception:
            pass
    if doc.get("idproof_file_id"):
        try:
            fs.delete(doc["idproof_file_id"])
        except Exception:
            pass

    return {"message": "Student deleted"}


# ---------------- DOWNLOAD FILE ----------------
@router.get("/file/{file_id}")
def download_file(file_id: str):
    if not ObjectId.is_valid(file_id):
        raise HTTPException(status_code=400, detail="Invalid file id")

    try:
        gfile = fs.get(ObjectId(file_id))
    except Exception:
        raise HTTPException(status_code=404, detail="File not found")

    # Use the original content type
    return StreamingResponse(gfile, media_type=gfile.content_type, headers={"Content-Disposition": f'attachment; filename="{gfile.filename}"'})