from fastapi import APIRouter

from app.api.v1 import (
    academics,
    admin,
    admin_ai,
    ai_tutor,
    auth,
    books,
    fun_learning_and_flashcards,
    funzone,
    gamification_and_recommendations,
    library,
    past_paper_intelligence,
    planner,
    practice_and_exams,
    progress,
    question_bank,
    resources,
    students,
)

api_v1_router = APIRouter()
api_v1_router.include_router(auth.router)
api_v1_router.include_router(academics.router)
api_v1_router.include_router(students.router)
api_v1_router.include_router(admin.router)
api_v1_router.include_router(books.router)
api_v1_router.include_router(resources.router)
api_v1_router.include_router(library.router)
api_v1_router.include_router(planner.router)
api_v1_router.include_router(progress.router)
api_v1_router.include_router(ai_tutor.router)
api_v1_router.include_router(admin_ai.router)
api_v1_router.include_router(past_paper_intelligence.router)
api_v1_router.include_router(question_bank.router)
api_v1_router.include_router(practice_and_exams.router)
api_v1_router.include_router(fun_learning_and_flashcards.router)
api_v1_router.include_router(funzone.router)
api_v1_router.include_router(gamification_and_recommendations.router)
