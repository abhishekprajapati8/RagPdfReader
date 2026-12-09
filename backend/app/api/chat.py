from fastapi import APIRouter
from pydantic import BaseModel

from app.services.vector_service import search
from app.services.llm_service import answer_question, rewrite_question
from app.services.history_service import get_history, add_message, clear_history

router = APIRouter()


class ChatRequest(BaseModel):
    question: str
    document_id: str | None = None
    session_id: str | None = None


@router.post("/chat")
def chat(payload: ChatRequest):
    question = payload.question.strip()
    if not question:
        return {"success": False, "message": "Question is required"}

    session_id = payload.session_id or "default"

    # 1. Load history (the chat still works if Redis is down)
    try:
        history = get_history(session_id)
    except Exception as exc:
        print(f"[chat] could not load history: {exc}")
        history = []

    # 2. Turn follow-ups like "what about Story B?" into standalone questions
    standalone = rewrite_question(question, history)
    print("Standalone question:", standalone)      # debug, remove later

    # 3. Retrieve with the standalone question, answer with the original one
    contexts = search(standalone, payload.document_id, top_k=5)

    # DEBUG: show which chunks were retrieved (remove later)
    for i, c in enumerate(contexts):
        print(f"--- chunk {i} (page {c['metadata'].get('page')}) ---")
        print(c["text"][:200], "\n")

    result = answer_question(question, contexts, history)

    # 4. Save the question and the answer
    try:
        answer = result.get("answer") if isinstance(result, dict) else str(result)
        sources = result.get("sources") if isinstance(result, dict) else None
        add_message(session_id, "user", question)
        add_message(session_id, "assistant", answer, sources)
    except Exception as exc:
        print(f"[chat] could not save history: {exc}")

    return {
        "success": True,
        "data": result,
    }


@router.get("/chat/history/{session_id}")
def read_history(session_id: str):
    return {"success": True, "data": {"messages": get_history(session_id)}}


@router.delete("/chat/history/{session_id}")
def delete_history(session_id: str):
    clear_history(session_id)
    return {"success": True}