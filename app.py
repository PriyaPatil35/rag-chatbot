import os
from pathlib import Path

from dotenv import load_dotenv

from langchain_community.document_loaders import (
    TextLoader,
    PyPDFLoader,
    Docx2txtLoader,
)

from langchain_text_splitters import RecursiveCharacterTextSplitter

from langchain_google_genai import GoogleGenerativeAIEmbeddings

from langchain_chroma import Chroma


# =========================================================
# 1. LOAD ENVIRONMENT VARIABLES
# =========================================================

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    raise ValueError(
        "GOOGLE_API_KEY not found in .env file."
    )


# =========================================================
# 2. PROJECT PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

DOCUMENTS_DIR = BASE_DIR / "data" / "documents"

CHROMA_DIR = BASE_DIR / "chroma_db"


# =========================================================
# 3. CHECK DOCUMENT FOLDER
# =========================================================

if not DOCUMENTS_DIR.exists():
    DOCUMENTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    raise FileNotFoundError(
        f"Document folder was created at:\n{DOCUMENTS_DIR}\n\n"
        "Please put your TXT, PDF or DOCX files inside this folder "
        "and run the program again."
    )


# =========================================================
# 4. LOAD DOCUMENTS
# =========================================================

def load_documents():

    documents = []

    supported_extensions = {
        ".txt",
        ".pdf",
        ".docx"
    }

    files = [
        file
        for file in DOCUMENTS_DIR.rglob("*")
        if file.is_file()
        and file.suffix.lower() in supported_extensions
    ]

    if not files:
        raise FileNotFoundError(
            f"No supported documents found in:\n{DOCUMENTS_DIR}\n\n"
            "Supported formats: TXT, PDF, DOCX"
        )

    print("\n========== LOADING DOCUMENTS ==========\n")

    for file_path in files:

        try:

            extension = file_path.suffix.lower()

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
                continue

            loaded_documents = loader.load()

            for document in loaded_documents:

                document.metadata["source"] = file_path.name

                document.metadata["file_path"] = str(
                    file_path
                )

            documents.extend(
                loaded_documents
            )

            print(
                f"Loaded successfully: {file_path.name}"
            )

        except Exception as error:

            print(
                f"ERROR loading {file_path.name}: {error}"
            )

    print(
        f"\nTotal loaded document pages/files: "
        f"{len(documents)}"
    )

    return documents


# =========================================================
# 5. LOAD ALL DOCUMENTS
# =========================================================

documents = load_documents()


# =========================================================
# 6. SPLIT DOCUMENTS INTO CHUNKS
# =========================================================

print("\n========== SPLITTING DOCUMENTS ==========\n")

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200
)

chunks = text_splitter.split_documents(
    documents
)

print(
    f"Total chunks created: {len(chunks)}"
)


# =========================================================
# 7. CREATE GEMINI EMBEDDINGS
# =========================================================

print("\n========== CREATING EMBEDDINGS ==========\n")

embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    google_api_key=GOOGLE_API_KEY
)


# =========================================================
# 8. CREATE / UPDATE CHROMA DATABASE
# =========================================================

print("\n========== CREATING VECTOR DATABASE ==========\n")

vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    persist_directory=str(CHROMA_DIR)
)


# =========================================================
# 9. SUCCESS MESSAGE
# =========================================================

print("\n==========================================")
print("VECTOR DATABASE CREATED SUCCESSFULLY!")
print("==========================================")

print(
    f"\nDocuments folder:\n{DOCUMENTS_DIR}"
)

print(
    f"\nChroma database:\n{CHROMA_DIR}"
)

print(
    f"\nNumber of documents/pages: {len(documents)}"
)

print(
    f"Number of chunks: {len(chunks)}"
)

print("\nYour RAG knowledge base is ready.")