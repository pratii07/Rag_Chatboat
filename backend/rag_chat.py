
import os
import hashlib
import re

import redis

from dotenv import load_dotenv
from openai import OpenAI
from pymilvus import MilvusClient
from sentence_transformers import SentenceTransformer


# ==========================================
# Environment Variables
# ==========================================

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))


# ==========================================
# Zilliz Configuration
# ==========================================

COLLECTION_NAME = "knowledge_base"

zilliz_client = None
embedding_model = None
redis_client = None


def get_zilliz_client():
    """Connect to Zilliz Cloud only when needed."""

    global zilliz_client

    if zilliz_client is None:

        uri = os.getenv("ZILLIZ_URI")
        token = os.getenv("ZILLIZ_TOKEN")

        if not uri or not token:
            raise RuntimeError(
                "ZILLIZ_URI or ZILLIZ_TOKEN is missing."
            )

        zilliz_client = MilvusClient(
            uri=uri,
            token=token
        )

        if not zilliz_client.has_collection(COLLECTION_NAME):
            raise RuntimeError(
                f"Zilliz collection '{COLLECTION_NAME}' does not exist."
            )

    return zilliz_client


# ==========================================
# Embedding Model
# ==========================================

def get_embedding_model():
    """Load the embedding model only when needed."""

    global embedding_model

    if embedding_model is None:

        try:
            embedding_model = SentenceTransformer(
                "all-MiniLM-L6-v2"
            )

        except Exception as exc:

            raise RuntimeError(
                "Could not load all-MiniLM-L6-v2 embedding model."
            ) from exc

    return embedding_model


# ==========================================
# Redis Configuration
# ==========================================

def get_redis_client():
    """Create Redis client once."""

    global redis_client

    if redis_client is None:

        redis_url = os.getenv(
            "REDIS_URL",
            "redis://localhost:6379/0"
        )

        redis_client = redis.Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        )

    return redis_client


# ==========================================
# Cache Functions
# ==========================================

def normalize_question(question):

    return re.sub(
        r"\s+",
        " ",
        question.strip()
    ).lower()


def get_answer_cache_key(question):

    normalized = normalize_question(question)

    digest = hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()

    return f"rag:answer:{digest}"


def get_cached_answer(question):

    try:
        return get_redis_client().get(
            get_answer_cache_key(question)
        )

    except redis.RedisError:
        return None


def cache_answer(question, answer):

    try:

        ttl = int(
            os.getenv("REDIS_CACHE_TTL_SECONDS", "3600")
        )

        get_redis_client().setex(
            get_answer_cache_key(question),
            ttl,
            answer
        )

    except (redis.RedisError, ValueError):
        pass


# ==========================================
# RAG Function
# ==========================================

def ask_rag(question):

    # --------------------------------------
    # 1. Check Redis Cache
    # --------------------------------------

    cached_answer = get_cached_answer(question)

    if cached_answer is not None:

        print("Redis cache hit")

        return cached_answer

    print("Redis cache miss")


    # --------------------------------------
    # 2. Generate Question Embedding
    # --------------------------------------

    model = get_embedding_model()

    question_embedding = model.encode(
        question
    ).tolist()


    # --------------------------------------
    # 3. Search Documents in Zilliz
    # --------------------------------------

    client = get_zilliz_client()

    results = client.search(
        collection_name=COLLECTION_NAME,
        data=[question_embedding],
        anns_field="vector",
        limit=3,
        output_fields=[
            "text",
            "source",
            "chunk_id"
        ],
        search_params={
            "metric_type": "COSINE",
            "params": {}
        }
    )


    # --------------------------------------
    # 4. Show Retrieved Documents
    # --------------------------------------

    print("\n" + "=" * 50)
    print("RETRIEVED DOCUMENTS")
    print("=" * 50)

    relevant_documents = []

    hits = results[0] if results else []

    for i, hit in enumerate(hits, start=1):

        entity = hit.get("entity", {})

        document = entity.get("text", "")

        score = hit.get("distance", 0)

        print(f"\nDocument {i}")
        print(f"Similarity Score: {score}")
        print(f"Content: {document}")

        # COSINE similarity: higher score means more similar.
        if document and score >= 0.35:

            relevant_documents.append(document)


    # --------------------------------------
    # 5. Check Relevant Information
    # --------------------------------------

    if not relevant_documents:

        answer = (
            "I don't have enough information "
            "in my knowledge base."
        )

        cache_answer(question, answer)

        return answer


    # --------------------------------------
    # 6. Create Context
    # --------------------------------------

    context = "\n\n".join(
        relevant_documents
    )

    print("\n" + "=" * 50)
    print("CONTEXT SENT TO DEEPSEEK")
    print("=" * 50)

    print(context)


    # --------------------------------------
    # 7. Create RAG Prompt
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
    # 8. Send Context to DeepSeek
    # --------------------------------------

    api_key = os.getenv("DEEPSEEK_API_KEY")

    if not api_key:

        raise RuntimeError(
            "DEEPSEEK_API_KEY is missing from the root .env file."
        )

    deepseek_client = OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com"
    )

    response = deepseek_client.chat.completions.create(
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
    # 9. Return Final Answer
    # --------------------------------------

    answer = response.choices[0].message.content

    cache_answer(question, answer)

    return answer


# ==========================================
# Run Directly
# ==========================================

if __name__ == "__main__":

    question = input("Ask your question: ")

    answer = ask_rag(question)

    print("\nAnswer:")
    print(answer)
