import logging
import os
import time

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_google_genai import ChatGoogleGenerativeAI


# ============================================================
# 1. Load environment variables
# ============================================================

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    raise ValueError("GOOGLE_API_KEY not found in .env file")


# ============================================================
# 2. Logging configuration
# ============================================================

os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    filename="logs/chatbot.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# ============================================================
# 3. Create FastAPI application
# ============================================================

app = FastAPI(
    title="College RAG Chatbot API",
    description="RAG-powered College Information Chatbot API",
    version="1.0.0"
)


# ============================================================
# 4. Load embeddings
# ============================================================

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


# ============================================================
# 5. Load existing ChromaDB
# ============================================================

vectorstore = Chroma(
    persist_directory="./chroma_db",
    embedding_function=embeddings
)


# ============================================================
# 6. Create retriever
# ============================================================

retriever = vectorstore.as_retriever(
    search_kwargs={"k": 3}
)


# ============================================================
# 7. Create Gemini
# ============================================================

llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    temperature=0
)


# ============================================================
# 8. Request model
# ============================================================

class QuestionRequest(BaseModel):
    question: str


# ============================================================
# 9. Response text extraction
# ============================================================

def extract_answer(response):

    if isinstance(response.content, list):

        return "".join(
            block["text"]
            for block in response.content
            if isinstance(block, dict)
            and block.get("type") == "text"
            and "text" in block
        )

    return response.content


# ============================================================
# 10. Home endpoint
# ============================================================

@app.get("/")
def home():

    return {
        "message": "College RAG Chatbot API is running"
    }


# ============================================================
# 11. Health check
# ============================================================

@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# ============================================================
# 12. Ask endpoint
# ============================================================

@app.post("/ask")
def ask_question(request: QuestionRequest):

    start_time = time.time()

    question = request.question

    logger.info(
        f"Question received: {question}"
    )

    try:

        # ====================================================
        # Retrieve relevant documents
        # ====================================================

        retrieved_docs = retriever.invoke(question)

        logger.info(
            f"Retrieved {len(retrieved_docs)} documents"
        )


        # ====================================================
        # Create context
        # ====================================================

        context = "\n\n".join(
            doc.page_content
            for doc in retrieved_docs
        )


        # ====================================================
        # Create prompt
        # ====================================================

        prompt = f"""
You are a college information assistant.

Answer the question using ONLY the information
provided in the context below.

If the answer is not available in the context,
say:

"I don't have enough information in the provided documents."

Do not make up information.

Context:
{context}

Question:
{question}

Answer:
"""


        # ====================================================
        # Generate response using Gemini
        # ====================================================

        response = llm.invoke(prompt)


        # ====================================================
        # Extract clean answer
        # ====================================================

        answer = extract_answer(response)


        # ====================================================
        # Prepare sources
        # ====================================================

        sources = [
            doc.page_content
            for doc in retrieved_docs
        ]


        # ====================================================
        # Calculate response time
        # ====================================================

        response_time = round(
            time.time() - start_time,
            2
        )


        # ====================================================
        # Logging
        # ====================================================

        logger.info(
            f"Answer generated in {response_time} seconds"
        )

        logger.info(
            f"Answer: {answer}"
        )


        # ====================================================
        # Return response
        # ====================================================

        return {
            "question": question,
            "answer": answer,
            "sources": sources,
            "response_time": response_time
        }


    except Exception as e:

        response_time = round(
            time.time() - start_time,
            2
        )

        logger.error(
            f"Error while processing question: {str(e)}"
        )

        return {
            "question": question,
            "answer": "An error occurred while processing your question.",
            "sources": [],
            "response_time": response_time,
            "error": str(e)
        }