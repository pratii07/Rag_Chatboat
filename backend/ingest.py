import os

import chromadb
import redis
from chromadb.utils import embedding_functions


# --------------------------------
# 1. ChromaDB
# --------------------------------

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

client = chromadb.PersistentClient(
    path=os.path.join(PROJECT_ROOT, "chroma_db")
)


# --------------------------------
# 2. Embedding Model
# --------------------------------

embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)


# --------------------------------
# 3. Collection
# --------------------------------

collection = client.get_or_create_collection(
    name="knowledge_base",
    embedding_function=embedding_function
)


# --------------------------------
# 4. Better Chunking
# --------------------------------

def create_chunks(text, max_chars=250):

    # Empty lines ke basis par paragraphs banayenge
    paragraphs = [
        paragraph.strip()
        for paragraph in text.split("\n\n")
        if paragraph.strip()
    ]

    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:

        # Agar current chunk mein paragraph add kar sakte hain
        if len(current_chunk) + len(paragraph) <= max_chars:

            if current_chunk:
                current_chunk += "\n\n"

            current_chunk += paragraph

        else:

            # Current chunk save karo
            if current_chunk:
                chunks.append(current_chunk)

            # New chunk
            current_chunk = paragraph

    # Last chunk
    if current_chunk:
        chunks.append(current_chunk)

    return chunks


# --------------------------------
# 5. Read Documents
# --------------------------------

DATA_FOLDER = os.path.join(PROJECT_ROOT, "data")

for filename in os.listdir(DATA_FOLDER):

    file_path = os.path.join(DATA_FOLDER, filename)

    if not filename.endswith(".txt"):
        continue

    with open(file_path, "r", encoding="utf-8") as file:
        text = file.read()


    # --------------------------------
    # 6. Create Chunks
    # --------------------------------

    chunks = create_chunks(text)


    # --------------------------------
    # 7. Prepare Data
    # --------------------------------

    ids = []
    documents = []
    metadatas = []

    for i, chunk in enumerate(chunks):

        chunk_id = f"{filename}_{i}"

        ids.append(chunk_id)

        documents.append(chunk)

        metadatas.append({
            "source": filename,
            "chunk_id": i
        })


    # --------------------------------
    # 8. Store in ChromaDB
    # --------------------------------

    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas
    )


    print(f"{filename} → {len(chunks)} chunks added")

    # Chunks ko bhi screen par dekhenge
    for i, chunk in enumerate(chunks):

        print(f"\n  Chunk {i}:")

        print(chunk)


print("\nIngestion completed!")

try:
    cache = redis.Redis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    cache_keys = list(cache.scan_iter(match="rag:answer:*"))
    if cache_keys:
        cache.delete(*cache_keys)
    print("Redis answer cache cleared.")
except redis.RedisError:
    print("Redis unavailable; answer cache was not cleared.")
