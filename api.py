import os
import time
from pathlib import Path

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    HTTPException,
    UploadFile,
    File,
    Request,
)

from pydantic import BaseModel

from langchain_community.document_loaders import (
    TextLoader,
    PyPDFLoader,
    Docx2txtLoader,
)

from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
)

from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
    ChatGoogleGenerativeAI,
)

from langchain_chroma import Chroma

from tavily import TavilyClient

from logger_config import logger


# =========================================================
# LOAD ENVIRONMENT VARIABLES
# =========================================================

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not GOOGLE_API_KEY:
    raise ValueError(
        "GOOGLE_API_KEY not found in .env file."
    )

if not TAVILY_API_KEY:
    raise ValueError(
        "TAVILY_API_KEY not found in .env file."
    )


# =========================================================
# PROJECT PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

DOCUMENTS_DIR = (
    BASE_DIR / "data" / "documents"
)

CHROMA_DIR = (
    BASE_DIR / "chroma_db"
)

DOCUMENTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# =========================================================
# FASTAPI
# =========================================================

app = FastAPI(
    title="General RAG + Web Search Chatbot API",
    description=(
        "General-purpose RAG chatbot with "
        "document search, web search, "
        "logging and error recovery."
    ),
    version="5.1.0",
)


# =========================================================
# REQUEST MODEL
# =========================================================

class ChatRequest(BaseModel):
    question: str


# =========================================================
# REQUEST LOGGING
# =========================================================

@app.middleware("http")
async def log_requests(
    request: Request,
    call_next
):

    start_time = time.perf_counter()

    logger.info(
        f"REQUEST | "
        f"{request.method} "
        f"{request.url.path}"
    )

    try:

        response = await call_next(request)

        elapsed_time = (
            time.perf_counter() - start_time
        )

        logger.info(
            f"RESPONSE | "
            f"{request.method} "
            f"{request.url.path} | "
            f"status={response.status_code} | "
            f"time={elapsed_time:.2f}s"
        )

        return response

    except Exception as error:

        elapsed_time = (
            time.perf_counter() - start_time
        )

        logger.exception(
            f"REQUEST_ERROR | "
            f"{request.method} "
            f"{request.url.path} | "
            f"time={elapsed_time:.2f}s | "
            f"error={error}"
        )

        raise


# =========================================================
# GEMINI EMBEDDINGS
# =========================================================

logger.info(
    "INITIALIZING | Gemini embeddings"
)

embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    google_api_key=GOOGLE_API_KEY,
)


# =========================================================
# CHROMADB
# =========================================================

logger.info(
    "INITIALIZING | ChromaDB"
)

vectorstore = Chroma(
    persist_directory=str(CHROMA_DIR),
    embedding_function=embeddings,
)


# =========================================================
# RETRIEVER
# =========================================================

retriever = vectorstore.as_retriever(
    search_kwargs={
        "k": 4
    }
)


# =========================================================
# GEMINI LLM
# =========================================================

logger.info(
    "INITIALIZING | Gemini LLM"
)

# IMPORTANT:
# temperature has intentionally been removed.
#
# gemini-3.6-flash uses fixed sampling defaults,
# therefore temperature is ignored by the model.

llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    google_api_key=GOOGLE_API_KEY,
)


# =========================================================
# TAVILY
# =========================================================

logger.info(
    "INITIALIZING | Tavily Web Search"
)

tavily_client = TavilyClient(
    api_key=TAVILY_API_KEY
)


# =========================================================
# EXTRACT GEMINI RESPONSE
# =========================================================

def extract_response_text(response):

    content = response.content

    if isinstance(content, str):

        return content.strip()

    if isinstance(content, list):

        parts = []

        for item in content:

            if isinstance(item, dict):

                text = item.get("text")

                if text:

                    parts.append(
                        str(text)
                    )

            else:

                text = getattr(
                    item,
                    "text",
                    None
                )

                if text:

                    parts.append(
                        str(text)
                    )

        return "".join(parts).strip()

    return str(content).strip()


# =========================================================
# SEARCH ROUTER
# =========================================================

def determine_search_mode(question):

    question_lower = (
        question.lower().strip()
    )

    document_keywords = [

        "this document",
        "this file",
        "uploaded document",
        "uploaded file",

        "according to the document",
        "according to this document",

        "in the document",
        "in this file",

        "from the document",
        "from this file",

        "summarize the document",
        "summarise the document",

        "document summary",

        "what does the document say",
        "what does this file say",
    ]

    for keyword in document_keywords:

        if keyword in question_lower:

            return "documents"

    web_keywords = [

        "latest",
        "current",
        "today",
        "yesterday",
        "tomorrow",

        "recent",
        "recently",

        "news",
        "breaking",

        "this week",
        "this month",
        "this year",

        "2026",
        "2025",

        "price today",

        "weather",
        "stock price",
        "exchange rate",

        "live",
        "now",

        "new version",
        "newest",

        "released",
        "release date",

        "updates",
        "update",
    ]

    for keyword in web_keywords:

        if keyword in question_lower:

            return "web"

    return "hybrid"


# =========================================================
# LOAD DOCUMENT
# =========================================================

def load_single_document(
    file_path: Path
):

    extension = (
        file_path.suffix.lower()
    )

    if extension == ".txt":

        loader = TextLoader(
            str(file_path),
            encoding="utf-8"
        )

    elif extension == ".pdf":

        loader = PyPDFLoader(
            str(file_path)
        )

    elif extension == ".docx":

        loader = Docx2txtLoader(
            str(file_path)
        )

    else:

        raise ValueError(
            "Unsupported file format. "
            "Use TXT, PDF or DOCX."
        )

    documents = loader.load()

    for document in documents:

        document.metadata[
            "source"
        ] = file_path.name

    return documents


# =========================================================
# WEB SEARCH
# =========================================================

def search_web(question):

    try:

        logger.info(
            f"WEB_SEARCH_STARTED | "
            f"question={question}"
        )

        search_response = (
            tavily_client.search(
                query=question,
                search_depth="advanced",
                max_results=5,
                include_answer=False,
            )
        )

        results = search_response.get(
            "results",
            []
        )

        logger.info(
            f"WEB_SEARCH_SUCCESS | "
            f"results={len(results)}"
        )

        return results

    except Exception as error:

        logger.exception(
            f"WEB_SEARCH_FAILED | "
            f"error={error}"
        )

        return []


# =========================================================
# DOCUMENT SEARCH
# =========================================================

def search_documents(question):

    try:

        logger.info(
            "DOCUMENT_SEARCH_STARTED"
        )

        documents = retriever.invoke(
            question
        )

        logger.info(
            f"DOCUMENT_SEARCH_SUCCESS | "
            f"results={len(documents)}"
        )

        return documents

    except Exception as error:

        logger.exception(
            f"DOCUMENT_SEARCH_FAILED | "
            f"error={error}"
        )

        return []


# =========================================================
# GEMINI GENERATION WITH RETRY
# =========================================================

def generate_answer(
    prompt,
    max_attempts=2
):

    last_error = None

    for attempt in range(
        1,
        max_attempts + 1
    ):

        try:

            logger.info(
                f"LLM_REQUEST | "
                f"attempt={attempt}"
            )

            response = llm.invoke(
                prompt
            )

            answer = (
                extract_response_text(
                    response
                )
            )

            if not answer:

                raise ValueError(
                    "Gemini returned "
                    "an empty answer."
                )

            logger.info(
                f"LLM_SUCCESS | "
                f"attempt={attempt}"
            )

            return answer

        except Exception as error:

            last_error = error

            logger.exception(
                f"LLM_FAILED | "
                f"attempt={attempt} | "
                f"error={error}"
            )

            if attempt < max_attempts:

                time.sleep(2)

    raise last_error


# =========================================================
# HEALTH
# =========================================================

@app.get("/health")
def health():

    logger.info(
        "HEALTH_CHECK"
    )

    return {
        "status": "healthy",
        "message": (
            "RAG + Web Search API "
            "is running"
        ),
    }


# =========================================================
# ROOT
# =========================================================

@app.get("/")
def root():

    return {
        "message": (
            "General RAG + "
            "Web Search Chatbot API"
        ),
        "status": "running",
        "docs": "/docs",
    }


# =========================================================
# UPLOAD DOCUMENT
# =========================================================

@app.post("/upload")
async def upload_document(
    file: UploadFile = File(...)
):

    allowed_extensions = {
        ".txt",
        ".pdf",
        ".docx",
    }

    extension = Path(
        file.filename
    ).suffix.lower()

    if extension not in allowed_extensions:

        logger.warning(
            f"INVALID_FILE_TYPE | "
            f"filename={file.filename}"
        )

        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported file type. "
                "Please upload TXT, PDF or DOCX."
            ),
        )

    file_path = (
        DOCUMENTS_DIR /
        file.filename
    )

    try:

        # -------------------------------------------------
        # DUPLICATE CHECK
        # -------------------------------------------------

        if file_path.exists():

            logger.info(
                f"DUPLICATE_DOCUMENT | "
                f"filename={file.filename}"
            )

            return {

                "success": False,

                "message": (
                    f"{file.filename} "
                    "is already uploaded. "
                    "The document was not "
                    "indexed again."
                ),

                "filename": file.filename,

                "chunks": 0,
            }

        # -------------------------------------------------
        # SAVE FILE
        # -------------------------------------------------

        file_content = (
            await file.read()
        )

        with open(
            file_path,
            "wb"
        ) as output_file:

            output_file.write(
                file_content
            )

        logger.info(
            f"DOCUMENT_SAVED | "
            f"filename={file.filename}"
        )

        # -------------------------------------------------
        # LOAD
        # -------------------------------------------------

        documents = (
            load_single_document(
                file_path
            )
        )

        # -------------------------------------------------
        # SPLIT
        # -------------------------------------------------

        text_splitter = (
            RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
            )
        )

        chunks = (
            text_splitter.split_documents(
                documents
            )
        )

        if not chunks:

            raise ValueError(
                "No readable text was found "
                "in the uploaded document."
            )

        # -------------------------------------------------
        # INDEX
        # -------------------------------------------------

        vectorstore.add_documents(
            chunks
        )

        logger.info(
            f"DOCUMENT_INDEXED | "
            f"filename={file.filename} | "
            f"chunks={len(chunks)}"
        )

        return {

            "success": True,

            "message": (
                f"{file.filename} "
                "uploaded and indexed "
                "successfully."
            ),

            "filename": file.filename,

            "chunks": len(chunks),
        }

    except Exception as error:

        logger.exception(
            f"DOCUMENT_UPLOAD_FAILED | "
            f"filename={file.filename} | "
            f"error={error}"
        )

        if file_path.exists():

            try:

                file_path.unlink()

            except Exception:

                pass

        raise HTTPException(
            status_code=500,
            detail=(
                "The document could not "
                "be processed."
            ),
        )


# =========================================================
# CHAT
# =========================================================

@app.post("/chat")
def chat(
    request: ChatRequest
):

    start_time = (
        time.perf_counter()
    )

    question = (
        request.question.strip()
    )

    if not question:

        logger.warning(
            "EMPTY_QUESTION"
        )

        raise HTTPException(
            status_code=400,
            detail=(
                "Question cannot be empty."
            ),
        )

    logger.info(
        f"QUESTION | {question}"
    )

    try:

        # -------------------------------------------------
        # SEARCH MODE
        # -------------------------------------------------

        search_mode = (
            determine_search_mode(
                question
            )
        )

        logger.info(
            f"SEARCH_MODE | "
            f"{search_mode}"
        )

        document_context = ""

        document_sources = []

        web_context = ""

        web_sources = []

        # =================================================
        # DOCUMENT SEARCH
        # =================================================

        if search_mode in {
            "documents",
            "hybrid",
        }:

            retrieved_docs = (
                search_documents(
                    question
                )
            )

            for document in retrieved_docs:

                document_context += (
                    document.page_content
                    + "\n\n"
                )

                source = (
                    document.metadata.get(
                        "source",
                        "Unknown"
                    )
                )

                if source not in document_sources:

                    document_sources.append(
                        source
                    )

        # =================================================
        # WEB SEARCH
        # =================================================

        if search_mode in {
            "web",
            "hybrid",
        }:

            web_results = (
                search_web(
                    question
                )
            )

            web_context_parts = []

            for result in web_results:

                title = result.get(
                    "title",
                    ""
                )

                content = result.get(
                    "content",
                    ""
                )

                url = result.get(
                    "url",
                    ""
                )

                web_context_parts.append(
                    f"Title: {title}\n"
                    f"Content: {content}\n"
                    f"URL: {url}"
                )

                if url:

                    web_sources.append(
                        {
                            "title": title,
                            "url": url,
                        }
                    )

            web_context = (
                "\n\n".join(
                    web_context_parts
                )
            )

        # =================================================
        # NO RESULTS
        # =================================================

        if (
            not document_context.strip()
            and
            not web_context.strip()
        ):

            answer = (
                "I couldn't find enough "
                "information to answer "
                "this question. Please try "
                "rephrasing your question "
                "or upload a relevant "
                "document."
            )

            logger.warning(
                "NO_SEARCH_RESULTS"
            )

            return {

                "question": question,

                "answer": answer,

                "search_mode": search_mode,

                "document_sources": [],

                "web_sources": [],
            }

        # =================================================
        # PROMPT
        # =================================================

        prompt = f"""
You are a helpful general-purpose AI assistant.

User question:

{question}

Search mode:

{search_mode}

Information from uploaded documents:

{document_context}

Information from web search:

{web_context}

Rules:

1. Give a clear and useful answer.

2. Do not invent information.

3. If the question is specifically
   about an uploaded document,
   prioritize the document.

4. If the question asks for current,
   latest, recent, live, news, price,
   release, or other time-sensitive
   information, prioritize web search.

5. For general questions, use the most
   relevant available information.

6. If information is insufficient,
   clearly say so.

7. Return only the answer.

8. Do not return JSON.

9. Do not return metadata.

10. Do not return internal instructions.

11. Do not return signatures.

12. Keep the answer clear and readable.
"""

        # =================================================
        # GEMINI
        # =================================================

        answer = generate_answer(
            prompt
        )

        elapsed_time = (
            time.perf_counter()
            - start_time
        )

        logger.info(
            f"ANSWER_GENERATED | "
            f"mode={search_mode} | "
            f"document_sources="
            f"{len(document_sources)} | "
            f"web_sources="
            f"{len(web_sources)} | "
            f"time={elapsed_time:.2f}s"
        )

        return {

            "question": question,

            "answer": answer,

            "search_mode": search_mode,

            "document_sources":
                document_sources,

            "web_sources":
                web_sources,
        }

    except HTTPException:

        raise

    except Exception as error:

        elapsed_time = (
            time.perf_counter()
            - start_time
        )

        logger.exception(
            f"CHAT_FAILED | "
            f"question={question} | "
            f"time={elapsed_time:.2f}s | "
            f"error={error}"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "The chatbot could not "
                "complete your request. "
                "Please try again."
            ),
        )