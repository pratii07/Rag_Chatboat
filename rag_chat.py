import os
import chromadb
from dotenv import load_dotenv
from openai import OpenAI
from chromadb.utils import embedding_functions


load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")

if not api_key:
    raise ValueError(
        "DEEPSEEK_API_KEY not found. "
        "Please add it to your .env file."
    )


# ==========================================
# DeepSeek setup
# ==========================================

client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com"
)


# ==========================================
# ChromaDB setup
# ==========================================

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

chroma_client = chromadb.PersistentClient(
    path=os.path.join(PROJECT_ROOT, "chroma_db")
)

embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

collection = chroma_client.get_or_create_collection(
    name="knowledge_base",
    embedding_function=embedding_function
)


# ==========================================
# RAG function
# ==========================================

def ask_rag(question):

    # --------------------------------------
    # 1. Retrieve documents from ChromaDB
    # --------------------------------------

    if collection.count() == 0:
        return (
            "The knowledge base is empty. Add .txt files to the data folder "
            "and run ingest.py first."
        )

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

        return "I don't have enough information in my knowledge base."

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

    return response.choices[0].message.content


# ==========================================
# Run
# ==========================================

if __name__ == "__main__":

    question = input("Ask your question: ")

    answer = ask_rag(question)

    print("\nAnswer:")
    print(answer)
