from typing import Literal

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies.auth import require_role
from app.models.schemas import BatchImport, QuestionRequest, QuestionSearch, QuestionUpdate, VisitLog
from app.services.question_service import (
    add_question,
    delete_question,
    get_all_questions,
    get_metrics,
    get_question_by_id,
    get_question_count,
    import_questions,
    search_questions,
    track_visit,
    update_question,
)

router = APIRouter(prefix="/api/speaking", tags=["speaking"])

Part = Literal["part1", "part2", "part3"]

# How many random questions a practice session shows at once, so users get
# a fresh, manageable set each visit instead of paging through every
# question in the bank.
QUESTIONS_PER_SESSION = 10


# NOTE: literal-path routes (all-questions, search, count, metrics, import, visit)
# must be declared before the generic "/{part}" routes below, otherwise FastAPI
# would match them as a `part` path parameter instead.


@router.post("/visit")
async def log_visit(visit: VisitLog):
    track_visit(visit.user_id, visit.device_id, visit.page, visit.duration)
    return {"message": "Visit logged"}


@router.get("/all-questions", dependencies=[Depends(require_role("admin"))])
async def list_all_questions():
    return get_all_questions()


@router.get("/search", dependencies=[Depends(require_role("admin"))])
async def search_questions_endpoint(search: QuestionSearch):
    return {"results": search_questions(search.query)}


@router.get("/count", dependencies=[Depends(require_role("admin"))])
async def get_counts():
    return get_question_count()


@router.post("/import", dependencies=[Depends(require_role("admin"))])
async def import_batch_questions(import_data: BatchImport):
    success_count = import_questions([q.model_dump() for q in import_data.questions])
    return {"message": f"Imported {success_count} questions successfully"}


@router.get("/metrics", dependencies=[Depends(require_role("admin"))])
async def get_admin_metrics():
    return get_metrics()


@router.get("/{part}")
async def get_part_questions(part: Part):
    questions = get_all_questions(part, random_order=True, limit=QUESTIONS_PER_SESSION)
    return {"questions": [q["question"] for q in questions]}


@router.post("/{part}", dependencies=[Depends(require_role("admin"))])
async def add_part_question(part: Part, request: QuestionRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    new_id = add_question(part, request.question)
    return {"message": "Question added successfully", "question": request.question, "id": new_id}


@router.delete("/{part}/{question_id}", dependencies=[Depends(require_role("admin"))])
async def delete_part_question(part: Part, question_id: int):
    if get_question_by_id(part, question_id) is None:
        raise HTTPException(status_code=404, detail="Question not found")
    delete_question(part, question_id)
    return {"message": f"Question {question_id} deleted from {part}"}


@router.put("/{part}/{question_id}", dependencies=[Depends(require_role("admin"))])
async def update_part_question(part: Part, question_id: int, request: QuestionUpdate):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    success = update_question(part, question_id, request.question)
    if not success:
        raise HTTPException(status_code=404, detail="Question not found")
    return {"message": f"Question {question_id} updated in {part}"}
