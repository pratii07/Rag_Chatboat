
import os
import redis

from dotenv import load_dotenv
from pymilvus import MilvusClient
from fastembed import TextEmbedding


# --------------------------------
# 1. Load Environment Variables
# --------------------------------

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))


# --------------------------------
# 2. Zilliz Cloud Connection
# --------------------------------

client = MilvusClient(
    uri=os.getenv("ZILLIZ_URI"),
    token=os.getenv("ZILLIZ_TOKEN")
)

COLLECTION_NAME = "knowledge_base"

if not client.has_collection(COLLECTION_NAME):
    raise Exception(
        f"Collection '{COLLECTION_NAME}' does not exist!"
    )

print(f"Connected to Zilliz collection: {COLLECTION_NAME}")


# --------------------------------
# 3. Embedding Model (FastEmbed)
# --------------------------------

embedding_model = TextEmbedding(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


# --------------------------------
# 4. Create Chunks
# --------------------------------

def create_chunks(text, max_chars=250):

    paragraphs = [
        paragraph.strip()
        for paragraph in text.split("\n\n")
        if paragraph.strip()
    ]

    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:

        if len(current_chunk) + len(paragraph) <= max_chars:

            if current_chunk:
                current_chunk += "\n\n"

            current_chunk += paragraph

        else:

            if current_chunk:
                chunks.append(current_chunk)

            current_chunk = paragraph

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


# --------------------------------
# 5. Read Documents
# --------------------------------

DATA_FOLDER = os.path.join(PROJECT_ROOT, "data")

primary_key = 1

try:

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
        # 7. Generate Embeddings
        # --------------------------------

        embeddings = list(embedding_model.embed(chunks))

        records = []

        for i, (chunk, embedding) in enumerate(
            zip(chunks, embeddings)
        ):

            records.append({
                "primary_key": primary_key,
                "vector": embedding.tolist(),
                "text": chunk,
                "source": filename,
                "chunk_id": i
            })

            primary_key += 1

        # --------------------------------
        # 8. Store in Zilliz
        # --------------------------------

        if records:

            client.insert(
                collection_name=COLLECTION_NAME,
                data=records
            )

        print(f"{filename} → {len(chunks)} chunks added")

    print("\nIngestion completed!")

finally:
    client.close()


# --------------------------------
# 9. Clear Redis Cache
# --------------------------------

try:

    cache = redis.Redis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1
    )

    cache_keys = list(
        cache.scan_iter(match="rag:answer:*")
    )

    if cache_keys:
        cache.delete(*cache_keys)

    print("Redis answer cache cleared.")

except redis.RedisError:

    print("Redis unavailable; answer cache was not cleared.")
