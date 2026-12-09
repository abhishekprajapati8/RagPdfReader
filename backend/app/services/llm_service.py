import os
from langchain_groq import ChatGroq


def get_llm():
    return ChatGroq(
        api_key=os.getenv("GROQ_API_KEY"),
        model=os.getenv("LLM_MODEL", "openai/gpt-oss-20b"),
        temperature=0,
    )


def format_history(history, limit=6):
    """Turn the last few saved messages into plain text for the prompt."""
    return "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in (history or [])[-limit:]
    )


def rewrite_question(question, history):
    """Turn a follow-up like 'what about Story B?' into a standalone question."""
    if not history:
        return question

    prompt = f'''Rewrite the follow-up question as a standalone question that
makes sense without the conversation. Keep names and details.
Return ONLY the question.

CONVERSATION:
{format_history(history)}

FOLLOW-UP QUESTION: {question}

STANDALONE QUESTION:
'''
    try:
        rewritten = get_llm().invoke(prompt).content.strip()
        return rewritten or question
    except Exception as exc:
        print(f"[llm] rewrite failed, using original question: {exc}")
        return question


def answer_question(question, contexts, history=None):
    if not contexts:
        return {
            "answer": "I could not find relevant information in the uploaded PDF.",
            "sources": []
        }

    history_text = format_history(history)

    context_text = "\n\n".join(
        f"[Page {item['metadata'].get('page')}] {item['text']}"
        for item in contexts
    )

    prompt = f'''
You are a PDF question-answering assistant.

Answer using ONLY the PDF context below. Do not use outside knowledge.

Rules:
- If the context answers the question, answer it with exact names and numbers.
- If the PDF does not define the term but discusses it, say so in one short
  phrase and then summarise what the PDF says about it. For example:
  "The PDF doesn't define X directly, but it says ..."
- Say "I could not find that information in the PDF." only when the context
  has nothing related to the question.
- Do not invent facts.
- Use the conversation only to understand what the question refers to,
  never as a source of facts.

CONVERSATION SO FAR:
{history_text or "(none)"}

PDF CONTEXT:
{context_text}

QUESTION:
{question}

ANSWER:
'''

    response = get_llm().invoke(prompt)

    sources = []
    seen = set()
    for item in contexts:
        key = (
            item["metadata"].get("document_id"),
            item["metadata"].get("filename"),
            item["metadata"].get("page"),
        )
        if key not in seen:
            seen.add(key)
            sources.append({
                "document_id": key[0],
                "filename": key[1],
                "page": key[2],
            })

    answer = response.content
    if "could not find" in answer.lower():
        sources = []          # no sources when nothing was found

    return {"answer": answer, "sources": sources}