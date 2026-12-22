# 🤖 General RAG + Web Search Chatbot

A general-purpose AI chatbot built with **Retrieval-Augmented Generation (RAG)** that can answer questions using uploaded documents and current information from the web.

The application combines **FastAPI**, **Streamlit**, **ChromaDB**, **Google Gemini**, and **Tavily Web Search** to provide document-based and web-based answers through a simple chat interface.

---

## 🚀 Features

- 📄 Upload TXT, PDF, and DOCX documents
- 🔎 Search uploaded documents using RAG
- 🌐 Search the web for current information
- 🧠 Smart routing between:
  - Document Search
  - Web Search
  - Hybrid Search
- 🤖 Google Gemini-powered responses
- 🗃️ ChromaDB vector database
- 🔗 Display web sources
- 📚 Display document sources
- 🚫 Duplicate document detection
- ⚡ FastAPI backend
- 🎨 Streamlit frontend
- 📝 Application logging
- 🔄 Automatic Gemini retry
- 🛡️ Error handling and recovery
- 🔐 API keys stored using environment variables

---

# 🏗️ Architecture

```text
                    ┌──────────────────┐
                    │      User        │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │    Streamlit     │
                    │    Frontend      │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │     FastAPI      │
                    │     Backend      │
                    └────────┬─────────┘
                             │
                  ┌──────────┴──────────┐
                  │                     │
                  ▼                     ▼
          ┌───────────────┐     ┌───────────────┐
          │   ChromaDB    │     │    Tavily     │
          │ Vector Search  │     │  Web Search   │
          └───────┬───────┘     └───────┬───────┘
                  │                     │
                  └──────────┬──────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │   Google Gemini  │
                    │       LLM        │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │   Final Answer   │
                    │ + Source Links   │
                    └──────────────────┘