import sys
import os

# Add project root directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from rag_chat import ask_rag


app = FastAPI(title="LearnAI RAG API")


class AskRequest(BaseModel):
    question: str = Field(min_length=1)


class AskResponse(BaseModel):
    question: str
    answer: str


# Allow React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://0.0.0.0:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "LearnAI FastAPI backend is running"
    }


@app.post("/ask", response_model=AskResponse)
def ask_question(data: AskRequest):
    question = data.question.strip()

    if not question:
        raise HTTPException(status_code=422, detail="Question is required")

    answer = ask_rag(question)

    return {
        "question": question,
        "answer": answer
    }