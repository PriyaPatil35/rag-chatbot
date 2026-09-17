import os

from dotenv import load_dotenv
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_google_genai import ChatGoogleGenerativeAI


# Load API key
load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    raise ValueError("GOOGLE_API_KEY not found in .env file")


# 1. Load document
loader = TextLoader("data/college_info.txt")
documents = loader.load()

print("Number of documents:", len(documents))


# 2. Split document
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=50
)

chunks = text_splitter.split_documents(documents)

print("Number of chunks:", len(chunks))


# 3. Create embeddings
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


# 4. Create vector database
vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    persist_directory="./chroma_db"
)

print("Vector database created successfully!")


# 5. Create retriever
retriever = vectorstore.as_retriever(
    search_kwargs={"k": 3}
)


# 6. Create Gemini LLM
llm = ChatGoogleGenerativeAI(
  model="gemini-3.6-flash",
    temperature=0
)


# 7. Chat history

chat_history = []

# 8. Interactive chatbot

while True:

    question = input("\nYou: ")

    # Exit chatbot
    if question.lower() in ["exit", "quit", "bye"]:
        print("Chatbot: Goodbye!")
        break

    # 9. Retrieve relevant documents
    retrieved_docs = retriever.invoke(question)

    context = "\n\n".join(
        doc.page_content for doc in retrieved_docs
    )

    # 10. Convert chat history into text
    history_text = ""

    for user_message, bot_message in chat_history:
        history_text += f"""
User: {user_message}
Assistant: {bot_message}
"""

    # 11. Create prompt
    prompt = f"""
You are a college information assistant.

Use the provided context and conversation history
to answer the user's question.

Answer using ONLY information available in the context.

If the answer is not available in the context,
say: "I don't have enough information in the provided documents."

Conversation History:
{history_text}

Context:
{context}

Current Question:
{question}

Answer:
"""

    # 12. Send to Gemini
   response = llm.invoke(prompt)

if isinstance(response.content, list):
    answer = "".join(
        block["text"]
        for block in response.content
        if block.get("type") == "text"
    )
else:
    answer = response.content

print("\nChatbot:", answer)
    print("\nChatbot:", answer)

    # 13. Save conversation
    chat_history.append((question, answer))

    # 14. Display sources
    print("\nSources:")

    for i, doc in enumerate(retrieved_docs):
        print(f"\nSource {i + 1}:")
        print(doc.page_content)