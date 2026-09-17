import requests
import streamlit as st


# ============================================================
# 1. Page configuration
# ============================================================

st.set_page_config(
    page_title="College RAG Chatbot",
    page_icon="🎓",
    layout="wide"
)


# ============================================================
# 2. Custom CSS
# ============================================================

st.markdown(
    """
    <style>

    .main-title {
        font-size: 38px;
        font-weight: 700;
        margin-bottom: 5px;
    }

    .subtitle {
        font-size: 17px;
        color: #777777;
        margin-bottom: 25px;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# 3. FastAPI URL
# ============================================================

API_URL = "http://127.0.0.1:8000/ask"


# ============================================================
# 4. Sidebar
# ============================================================

with st.sidebar:

    st.title("🎓 College RAG")

    st.markdown("---")

    st.subheader("About")

    st.write(
        "This chatbot uses Retrieval-Augmented Generation "
        "(RAG) to answer questions from college information."
    )

    st.markdown("---")

    st.subheader("Architecture")

    st.write("🌐 Streamlit")
    st.write("⚡ FastAPI")
    st.write("🗄️ ChromaDB")
    st.write("🧠 HuggingFace Embeddings")
    st.write("✨ Gemini")

    st.markdown("---")

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True
    ):

        st.session_state.messages = []

        st.rerun()


# ============================================================
# 5. Main heading
# ============================================================

st.markdown(
    '<div class="main-title">'
    '🎓 College Information Chatbot'
    '</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Ask questions about courses, eligibility, fees, '
    'hostel, library, scholarships and placements.'
    '</div>',
    unsafe_allow_html=True
)


# ============================================================
# 6. Chat history
# ============================================================

if "messages" not in st.session_state:

    st.session_state.messages = []


# ============================================================
# 7. Welcome message
# ============================================================

if len(st.session_state.messages) == 0:

    st.info(
        "💡 Try asking: "
        "**What courses does the college offer?**"
    )


# ============================================================
# 8. Display previous messages
# ============================================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if (
            message["role"] == "assistant"
            and "sources" in message
        ):

            with st.expander("📚 View Sources"):

                for i, source in enumerate(
                    message["sources"]
                ):

                    st.write(
                        f"**Source {i + 1}:**"
                    )

                    st.write(source)


# ============================================================
# 9. Chat input
# ============================================================

question = st.chat_input(
    "Ask a question about the college..."
)


# ============================================================
# 10. Send question to FastAPI
# ============================================================

if question:

    # Display user message

    with st.chat_message("user"):

        st.markdown(question)


    # Save user message

    st.session_state.messages.append(
        {
            "role": "user",
            "content": question
        }
    )


    # Send request to FastAPI

    with st.spinner(
        "🤖 Getting answer..."
    ):

        try:

            response = requests.post(
                API_URL,
                json={
                    "question": question
                },
                timeout=60
            )


            # Check response

            if response.status_code == 200:

                data = response.json()

                answer = data.get(
                    "answer",
                    "No answer received."
                )

                sources = data.get(
                    "sources",
                    []
                )


            else:

                answer = (
                    f"FastAPI returned an error: "
                    f"{response.status_code}"
                )

                sources = []


        except requests.exceptions.ConnectionError:

            answer = (
                "❌ Could not connect to FastAPI. "
                "Please make sure the FastAPI server "
                "is running on port 8000."
            )

            sources = []


        except requests.exceptions.Timeout:

            answer = (
                "⏳ The request took too long. "
                "Please try again."
            )

            sources = []


        except Exception as e:

            answer = f"❌ Error: {str(e)}"

            sources = []


    # ========================================================
    # Display assistant answer
    # ========================================================

    with st.chat_message("assistant"):

        st.markdown(answer)


        # Display sources

        if sources:

            with st.expander(
                "📚 View Sources"
            ):

                for i, source in enumerate(
                    sources
                ):

                    st.write(
                        f"**Source {i + 1}:**"
                    )

                    st.write(source)


    # ========================================================
    # Save assistant response
    # ========================================================

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer,
            "sources": sources
        }
    )