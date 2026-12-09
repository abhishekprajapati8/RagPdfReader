import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000/api",
});

export async function uploadPdf(file) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await api.post("/documents/upload", formData);
  return response.data;
}

export async function getDocuments() {
  const response = await api.get("/documents");
  return response.data;
}

// One browser ID plus the document ID, so each PDF has its own conversation.
export function getSessionId(documentId) {
  let id = localStorage.getItem("docmind_session");
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem("docmind_session", id);
  }
  return documentId ? `${id}-${documentId}` : id;
}

export function newSession() {
  const id = crypto.randomUUID();
  localStorage.setItem("docmind_session", id);
  return id;
}

export async function askQuestion(question, documentId) {
  const response = await api.post("/chat", {
    question,
    document_id: documentId || null,
    session_id: getSessionId(documentId),
  });
  return response.data;
}

export async function fetchHistory(documentId) {
  const response = await api.get(`/chat/history/${getSessionId(documentId)}`);
  return response.data; // { success: true, data: { messages: [...] } }
}

export async function clearHistory(documentId) {
  const response = await api.delete(`/chat/history/${getSessionId(documentId)}`);
  return response.data;
}