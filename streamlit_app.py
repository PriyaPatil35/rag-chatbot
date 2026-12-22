import streamlit as st
import requests


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="General RAG + Web Search Chatbot",
    page_icon="🤖",
    layout="wide"
)


# =========================================================
# API
# =========================================================

API_URL = "http://127.0.0.1:8000"


# =========================================================
# SESSION STATE
# =========================================================

if "messages" not in st.session_state:
    st.session_state.messages = []


# =========================================================
# HEADER
# =========================================================

st.markdown(
    """
    <h1 style="text-align:center;">
        🤖 General RAG + Web Search Chatbot
    </h1>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <p style="text-align:center;">
        Ask questions about your documents or get current information from the web.
    </p>
    """,
    unsafe_allow_html=True
)


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.header("📚 Knowledge Base")

    uploaded_files = st.file_uploader(
        "Upload documents",
        type=["txt", "pdf", "docx"],
        accept_multiple_files=True
    )


    # =====================================================
    # PROCESS DOCUMENTS
    # =====================================================

    if uploaded_files:

        st.write(
            f"{len(uploaded_files)} file(s) selected."
        )

        if st.button(
            "📤 Process Documents",
            use_container_width=True
        ):

            for uploaded_file in uploaded_files:

                try:

                    files = {
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type
                        )
                    }

                    with st.spinner(
                        f"Processing {uploaded_file.name}..."
                    ):

                        response = requests.post(
                            f"{API_URL}/upload",
                            files=files,
                            timeout=180
                        )


                    if response.status_code == 200:

                        result = response.json()


                        if result.get("success") is True:

                            st.success(
                                f"✅ {result['filename']} "
                                "processed successfully."
                            )

                            st.caption(
                                f"Chunks created: "
                                f"{result['chunks']}"
                            )


                        elif result.get("success") is False:

                            st.warning(
                                f"⚠️ {result['message']}"
                            )


                        else:

                            st.warning(
                                "⚠️ Unexpected response from FastAPI."
                            )


                    else:

                        st.error(
                            f"❌ Failed to process "
                            f"{uploaded_file.name}"
                        )

                        st.code(
                            response.text
                        )


                except requests.exceptions.ConnectionError:

                    st.error(
                        "❌ Could not connect to FastAPI."
                    )

                    st.info(
                        "Start FastAPI first."
                    )


                except requests.exceptions.Timeout:

                    st.error(
                        f"⏱️ Processing timed out for "
                        f"{uploaded_file.name}"
                    )


                except Exception as error:

                    st.error(
                        f"Error: {error}"
                    )


    # =====================================================
    # CLEAR CHAT
    # =====================================================

    st.divider()

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True
    ):

        st.session_state.messages = []

        st.rerun()


    # =====================================================
    # SUPPORTED FILES
    # =====================================================

    st.divider()

    st.subheader("📄 Supported Files")

    st.write("✅ PDF")
    st.write("✅ TXT")
    st.write("✅ DOCX")


    # =====================================================
    # SMART SEARCH
    # =====================================================

    st.divider()

    st.subheader("🧠 Smart Search")

    st.write(
        "The chatbot automatically chooses between:"
    )

    st.write(
        "📄 Documents"
    )

    st.write(
        "🌐 Web"
    )

    st.write(
        "🔄 Hybrid"
    )


    # =====================================================
    # EXAMPLES
    # =====================================================

    st.divider()

    st.subheader("💡 Example Questions")

    st.write(
        "📄 According to the document, what is machine learning?"
    )

    st.write(
        "🌐 What is the latest version of Python?"
    )

    st.write(
        "🔄 What is machine learning?"
    )


# =========================================================
# CHAT HISTORY
# =========================================================

for message in st.session_state.messages:

    with st.chat_message(
        message["role"]
    ):

        st.markdown(
            message["content"]
        )


        # -------------------------------------------------
        # SEARCH MODE
        # -------------------------------------------------

        search_mode = message.get(
            "search_mode"
        )


        if search_mode == "documents":

            st.caption(
                "📄 Source: Uploaded Documents"
            )


        elif search_mode == "web":

            st.caption(
                "🌐 Source: Web Search"
            )


        elif search_mode == "hybrid":

            st.caption(
                "🔄 Source: Documents + Web"
            )


        # -------------------------------------------------
        # DOCUMENT SOURCES
        # -------------------------------------------------

        document_sources = message.get(
            "document_sources",
            []
        )


        if document_sources:

            st.markdown(
                "📄 **Document Sources**"
            )

            for source in document_sources:

                st.write(
                    f"• {source}"
                )


        # -------------------------------------------------
        # WEB SOURCES
        # -------------------------------------------------

        web_sources = message.get(
            "web_sources",
            []
        )


        if web_sources:

            st.markdown(
                "🌐 **Web Sources**"
            )


            for source in web_sources:

                title = source.get(
                    "title",
                    "Web Source"
                )

                url = source.get(
                    "url",
                    ""
                )


                if url:

                    st.markdown(
                        f"- [{title}]({url})"
                    )


# =========================================================
# CHAT INPUT
# =========================================================

question = st.chat_input(
    "Ask something..."
)


# =========================================================
# PROCESS QUESTION
# =========================================================

if question:

    # -----------------------------------------------------
    # USER MESSAGE
    # -----------------------------------------------------

    st.session_state.messages.append(
        {
            "role": "user",
            "content": question
        }
    )


    with st.chat_message("user"):

        st.markdown(
            question
        )


    # -----------------------------------------------------
    # ASSISTANT
    # -----------------------------------------------------

    with st.chat_message("assistant"):

        with st.spinner(
            "🧠 Thinking and searching..."
        ):

            try:

                response = requests.post(
                    f"{API_URL}/chat",
                    json={
                        "question": question
                    },
                    timeout=180
                )


                # =================================================
                # SUCCESS
                # =================================================

                if response.status_code == 200:

                    result = response.json()


                    answer = result.get(
                        "answer",
                        "No answer returned."
                    )


                    search_mode = result.get(
                        "search_mode",
                        "hybrid"
                    )


                    document_sources = result.get(
                        "document_sources",
                        []
                    )


                    web_sources = result.get(
                        "web_sources",
                        []
                    )


                    # ---------------------------------------------
                    # ANSWER
                    # ---------------------------------------------

                    st.markdown(
                        answer
                    )


                    # ---------------------------------------------
                    # SEARCH MODE
                    # ---------------------------------------------

                    if search_mode == "documents":

                        st.caption(
                            "📄 Source: Uploaded Documents"
                        )


                    elif search_mode == "web":

                        st.caption(
                            "🌐 Source: Web Search"
                        )


                    elif search_mode == "hybrid":

                        st.caption(
                            "🔄 Source: Documents + Web"
                        )


                    # ---------------------------------------------
                    # DOCUMENT SOURCES
                    # ---------------------------------------------

                    if document_sources:

                        st.markdown(
                            "📄 **Document Sources**"
                        )


                        for source in document_sources:

                            st.write(
                                f"• {source}"
                            )


                    # ---------------------------------------------
                    # WEB SOURCES
                    # ---------------------------------------------

                    if web_sources:

                        st.markdown(
                            "🌐 **Web Sources**"
                        )


                        for source in web_sources:

                            title = source.get(
                                "title",
                                "Web Source"
                            )

                            url = source.get(
                                "url",
                                ""
                            )


                            if url:

                                st.markdown(
                                    f"- [{title}]({url})"
                                )


                    # ---------------------------------------------
                    # SAVE CHAT
                    # ---------------------------------------------

                    st.session_state.messages.append(
                        {
                            "role": "assistant",

                            "content": answer,

                            "search_mode":
                                search_mode,

                            "document_sources":
                                document_sources,

                            "web_sources":
                                web_sources
                        }
                    )


                # =================================================
                # API ERROR
                # =================================================

                else:

                    st.error(
                        "FastAPI returned an error:"
                    )

                    st.code(
                        response.text
                    )


            # =====================================================
            # CONNECTION ERROR
            # =====================================================

            except requests.exceptions.ConnectionError:

                st.error(
                    "❌ Could not connect to FastAPI."
                )

                st.info(
                    "Make sure FastAPI is running."
                )


            # =====================================================
            # TIMEOUT
            # =====================================================

            except requests.exceptions.Timeout:

                st.error(
                    "⏱️ Request timed out."
                )


            # =====================================================
            # OTHER ERROR
            # =====================================================

            except Exception as error:

                st.error(
                    f"Unexpected error: {error}"
                )