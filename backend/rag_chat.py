import os
import hashlib
import re

import chromadb
import redis
from dotenv import load_dotenv
from openai import OpenAI
from chromadb.utils import embedding_functions


# ==========================================
# ChromaDB setup
# ==========================================

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

chroma_client = chromadb.PersistentClient(
    path=os.path.join(PROJECT_ROOT, "chroma_db")
)

collection = None
redis_client = None


def get_collection():
    """Load the local embedding model only when a RAG request needs it."""
    global collection
    if collection is None:
        try:
            embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name="all-MiniLM-L6-v2",
                local_files_only=True,
            )
            collection = chroma_client.get_or_create_collection(
                name="knowledge_base",
                embedding_function=embedding_function,
            )
        except Exception as exc:
            raise RuntimeError(
                "Could not load the all-MiniLM-L6-v2 embedding model. "
                "Connect to the internet once to download it, then retry."
            ) from exc
    return collection


def get_redis_client():
    """Create a Redis client once. Cache errors do not break RAG requests."""
    global redis_client
    load_dotenv()
    if redis_client is None:
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        redis_client = redis.Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
    return redis_client


def normalize_question(question):
    return re.sub(r"\s+", " ", question.strip()).lower()


def get_answer_cache_key(question):
    normalized = normalize_question(question)
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return f"rag:answer:{digest}"


def get_cached_answer(question):
    try:
        return get_redis_client().get(get_answer_cache_key(question))
    except redis.RedisError:
        return None


def cache_answer(question, answer):
    try:
        load_dotenv()
        ttl = int(os.getenv("REDIS_CACHE_TTL_SECONDS", "3600"))
        get_redis_client().setex(get_answer_cache_key(question), ttl, answer)
    except (redis.RedisError, ValueError):
        pass


# ==========================================
# RAG function
# ==========================================

def ask_rag(question):

    cached_answer = get_cached_answer(question)
    if cached_answer is not None:
        print("Redis cache hit")
        return cached_answer

    print("Redis cache miss")
    collection = get_collection()

    # --------------------------------------
    # 1. Retrieve documents from ChromaDB
    # --------------------------------------

    if collection.count() == 0:
        answer = (
            "The knowledge base is empty. Add .txt files to the data folder "
            "and run `python -m backend.ingest` first."
        )
        cache_answer(question, answer)
        return answer

    results = collection.query(
        query_texts=[question],
        n_results=3
    )

    documents = results["documents"][0]
    distances = results["distances"][0]

    # --------------------------------------
    # 2. Show retrieved documents
    # --------------------------------------

    print("\n" + "=" * 50)
    print("RETRIEVED DOCUMENTS")
    print("=" * 50)

    relevant_documents = []

    for i, (document, distance) in enumerate(
        zip(documents, distances),
        start=1
    ):

        print(f"\nDocument {i}")
        print(f"Distance: {distance}")
        print(f"Content: {document}")

        # ----------------------------------
        # Keep only relevant documents
        # ----------------------------------

        if distance < 0.6:
            relevant_documents.append(document)

    # --------------------------------------
    # 3. Check if relevant information exists
    # --------------------------------------

    if not relevant_documents:

        answer = "I don't have enough information in my knowledge base."
        cache_answer(question, answer)
        return answer

    # --------------------------------------
    # 4. Create context from relevant docs
    # --------------------------------------

    context = "\n\n".join(relevant_documents)

    print("\n" + "=" * 50)
    print("CONTEXT SENT TO DEEPSEEK")
    print("=" * 50)
    print(context)

    # --------------------------------------
    # 5. Create RAG prompt
    # --------------------------------------

    prompt = f"""
You are a helpful programming learning assistant.

Answer the user's question using ONLY the information
provided in the context.

Do not use unrelated information.

If the answer is not present in the context,
say:

"I don't have enough information in my knowledge base."

Context:
{context}

Question:
{question}

Answer:
"""

    # --------------------------------------
    # 6. Send context to DeepSeek
    # --------------------------------------

    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("DEEPSEEK_API_KEY is missing from the root .env file.")

    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": "You are a helpful programming tutor."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        stream=False
    )

    # --------------------------------------
    # 7. Return final answer
    # --------------------------------------

    answer = response.choices[0].message.content
    cache_answer(question, answer)
    return answer


# ==========================================
# Run
# ==========================================

if __name__ == "__main__":

    question = input("Ask your question: ")

    answer = ask_rag(question)

    print("\nAnswer:")
    print(answer)
