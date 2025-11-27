# models.py
from pydantic import BaseModel, Field, validator
from typing import Optional
from bson import ObjectId

# PyObjectId to let pydantic handle MongoDB ObjectId
class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)


# ---------- Create model (used for POST form fields) ----------
class StudentCreate(BaseModel):
    name: str
    age: int
    computer_marks_percent: float
    email: Optional[str] = None

    @validator("age")
    def validate_age(cls, v):
        if v < 8 or v > 16:
            raise ValueError("Age must be between 8 and 16 years")
        return v

    @validator("computer_marks_percent")
    def validate_marks(cls, v):
        if v < 60:
            raise ValueError("Computer marks must be 60% or above")
        return v


# ---------- Update model (partial fields allowed) ----------
class StudentUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    computer_marks_percent: Optional[float] = None
    email: Optional[str] = None

    @validator("age")
    def validate_age(cls, v):
        if v is not None and (v < 8 or v > 16):
            raise ValueError("Age must be between 8 and 16 years")
        return v

    @validator("computer_marks_percent")
    def validate_marks(cls, v):
        if v is not None and v < 60:
            raise ValueError("Computer marks must be 60% or above")
        return v


# ---------- DB model used for responses if needed ----------
class StudentDB(BaseModel):
    id: PyObjectId = Field(..., alias="_id")
    name: str
    age: int
    computer_marks_percent: float
    email: Optional[str] = None
    marksheet_file_id: Optional[PyObjectId] = None
    idproof_file_id: Optional[PyObjectId] = None

    class Config:
        json_encoders = {ObjectId: str}
        allow_population_by_field_name = True