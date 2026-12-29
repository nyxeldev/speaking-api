from typing import Literal

from pydantic import BaseModel, Field

class AdminLogin(BaseModel):
    username: str
    password: str

class AdminUpdate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=200)

class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

class QuestionUpdate(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

class QuestionSearch(BaseModel):
    query: str = Field(min_length=1, max_length=200)

class QuestionImportItem(BaseModel):
    part: Literal["part1", "part2", "part3"]
    question: str = Field(min_length=1, max_length=1000)

class BatchImport(BaseModel):
    questions: list[QuestionImportItem]

class VisitLog(BaseModel):
    user_id: str = Field(max_length=200)
    device_id: str = Field(max_length=200)
    page: str = Field(max_length=50)
    duration: int = Field(ge=0, le=86400)