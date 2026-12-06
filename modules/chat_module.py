
import streamlit as st
import chromadb
import hashlib
import io
import re

from difflib import SequenceMatcher
from pypdf import PdfReader
from modules.ai_helper import ask_ai


DB_PATH = "chroma_db"
COLLECTION_NAME = "career_documents"

RELEVANCE_THRESHOLD = 1.20
MAX_KEYWORD_RESULTS = 6
MAX_RESULTS = 4
DUPLICATE_THRESHOLD = 0.82


# STEP 1: Recover page number
def recover_page_number(metadata, record_id=None):
    page = metadata.get("page")

    if page is not None:
        return page

    if record_id:
        match = re.search(r"_page(\d+)_chunk", record_id)

        if match:
            return int(match.group(1))

    return "Unknown"


# STEP 2: Identify question type
def is_comparison_question(question):
    words = set(re.findall(r"[a-zA-Z]+", question.lower()))

    return bool(words.intersection({
        "compare", "comparison", "difference",
        "differences", "versus", "across"
    }))


def get_target_terms(question):
    question = question.lower()

    return [
        term for term in ["internship", "placement"]
        if re.search(r"\b" + term + r"\b", question)
    ]


def classify_question_intent(question):
    q = question.lower()

    if re.search(
        r"\b(stipend|allowance|salary|payment|paid|unpaid|"
        r"compensation|remuneration)\b", q
    ):
        return "stipend"

    if re.search(
        r"\b(eligibility|eligible|who can apply|qualification|"
        r"qualifications|degree|branch|year of study|which students)\b",
        q
    ):
        return "eligibility"

    if re.search(
        r"\b(deadline|last date|important dates|start date|"
        r"end date|application date|when to apply)\b", q
    ):
        return "dates"

    if re.search(
        r"\b(duration|how long|period of internship|"
        r"months long|weeks long)\b", q
    ):
        return "duration"

    if re.search(
        r"\b(remote|hybrid|onsite|on-site|work mode|"
        r"work location|location|where is|where will)\b", q
    ):
        return "location"

    if re.search(
        r"\b(resume|cv|documents|certificates|"
        r"application documents|submit|upload)\b", q
    ):
        return "documents"

    if re.search(
        r"\b(selection|shortlist|interview|assessment|"
        r"selection process|recruitment process)\b", q
    ):
        return "selection"

    if re.search(
        r"\b(skill|skills|know|knowledge|technology|"
        r"technologies|tool|tools|python|sql|excel|"
        r"spreadsheet|machine learning|programming|"
        r"compulsory|mandatory|optional|required)\b", q
    ):
        return "skills"

    return "general"


# STEP 3: Intent keywords
INTENT_TERMS = {
    "skills": [
        "python", "sql", "excel", "spreadsheet",
        "spreadsheets", "google sheets",
        "machine learning", "data handling",
        "data analysis", "communication",
        "willingness to learn", "programming",
        "analytical skills", "technical skills",
        "computer skills"
    ],

    "eligibility": [
        "eligible", "eligibility", "students",
        "second year", "third year", "first year",
        "undergraduate", "graduate", "degree",
        "branch", "engineering", "science",
        "information technology", "pursuing",
        "enrolled", "academic"
    ],

    "stipend": [
        "stipend", "allowance", "unpaid",
        "paid", "salary", "compensation",
        "remuneration", "per month", "monthly",
        "rupees", "inr", "₹"
    ],

    "dates": [
        "deadline", "last date", "application date",
        "start date", "end date", "important dates",
        "apply by", "commencement"
    ],

    "duration": [
        "duration", "months", "weeks",
        "internship period", "training period",
        "project period"
    ],

    "location": [
        "remote", "hybrid", "onsite", "on-site",
        "work mode", "location", "office",
        "work from home"
    ],

    "documents": [
        "resume", "cv", "documents",
        "certificates", "application form",
        "identity proof", "transcript"
    ],

    "selection": [
        "selection", "interview", "shortlist",
        "assessment", "screening",
        "evaluation", "selection process"
    ]
}


# STEP 4: Exact whole-word and phrase matching
def contains_term(text, term):
    text = text.lower().strip()
    term = term.lower().strip()

    if term == "₹":
        return "₹" in text

    # Treat underscores in filenames as separators.
    pattern = r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"

    return re.search(pattern, text) is not None


def passage_matches_intent(document, intent, question):
    if intent == "general":
        return True

    text = document.lower()

    if intent == "skills":
        specific_terms = [
            "python", "sql", "excel", "spreadsheet",
            "google sheets", "machine learning",
            "programming", "communication"
        ]

        requested_terms = [
            term for term in specific_terms
            if contains_term(question, term)
        ]

        if requested_terms:
            return any(
                contains_term(text, term)
                for term in requested_terms
            )

    terms = INTENT_TERMS.get(intent, [])

    return any(
        contains_term(text, term)
        for term in terms
    )


# STEP 5: Keyword retrieval
def keyword_search(question, collection, sources):

    results = []

    intent = classify_question_intent(question)
    comparison = is_comparison_question(question)
    target_terms = get_target_terms(question)

    stop_words = {
        "what", "which", "who", "where", "when", "how",
        "does", "did", "are", "the", "and", "or", "for",
        "from", "with", "that", "this", "into", "your",
        "their", "they", "them", "you", "can", "could",
        "would", "should", "tell", "about", "please",
        "is", "was", "were", "has", "have", "had",
        "not", "but", "its", "also", "expected",
        "expect", "needed", "need", "required",
        "requirements", "explain", "list", "give",
        "mention", "in", "of", "to", "do", "both",
        "internship", "placement", "skills", "skill",
        "eligibility", "eligible", "stipend",
        "allowance", "dates", "duration",
        "documents", "selection", "process"
    }

    question_words = re.findall(
        r"[a-zA-Z0-9]+",
        question.lower()
    )

    keywords = list(dict.fromkeys(
        word for word in question_words
        if len(word) > 2 and word not in stop_words
    ))

    for source in sources:

        if target_terms and not comparison:
            if not any(
                contains_term(source, term)
                for term in target_terms
            ):
                continue

        data = collection.get(
            where={"source": source},
            include=["documents", "metadatas"]
        )

        documents = data.get("documents") or []
        metadatas = data.get("metadatas") or []
        record_ids = data.get("ids") or []

        for document, metadata, record_id in zip(
            documents, metadatas, record_ids
        ):

            metadata = dict(metadata or {})

            metadata["page"] = recover_page_number(
                metadata, record_id
            )

            searchable_text = document.lower()

            if not passage_matches_intent(
                searchable_text, intent, question
            ):
                continue

            document_words = set(
                re.findall(r"[a-zA-Z0-9]+", searchable_text)
            )

            matches = [
                word for word in keywords
                if word in document_words
            ]

            intent_matches = sum(
                1 for term in INTENT_TERMS.get(intent, [])
                if contains_term(searchable_text, term)
            )

            if intent == "general":
                if not matches:
                    continue

            elif intent_matches == 0:
                continue

            score = len(matches) + (intent_matches * 2)

            metadata["_keyword_match"] = True
            metadata["_keyword_score"] = score

            results.append((document, metadata, score))

    results.sort(
        key=lambda item: item[2],
        reverse=True
    )

    if comparison:
        selected = []
        source_counts = {}

        for document, metadata, score in results:
            source = metadata.get("source", "Unknown")

            if source_counts.get(source, 0) >= 2:
                continue

            selected.append((document, metadata, score))

            source_counts[source] = (
                source_counts.get(source, 0) + 1
            )

        return selected

    return results[:MAX_KEYWORD_RESULTS]


# STEP 6: Duplicate detection
def are_duplicate_passages(
    document_one,
    document_two,
    metadata_one,
    metadata_two
):

    if metadata_one.get("source") != metadata_two.get("source"):
        return False

    if metadata_one.get("page") != metadata_two.get("page"):
        return False

    text_one = " ".join(document_one.lower().split())
    text_two = " ".join(document_two.lower().split())

    if text_one == text_two:
        return True

    if not text_one or not text_two:
        return False

    similarity = SequenceMatcher(
        None, text_one, text_two
    ).ratio()

    return similarity >= DUPLICATE_THRESHOLD


def deduplicate_results(results):

    unique_results = []

    for document, metadata, distance in results:

        metadata = dict(metadata or {})
        duplicate_found = False

        for index, (
            existing_document,
            existing_metadata,
            existing_distance
        ) in enumerate(unique_results):

            if are_duplicate_passages(
                document,
                existing_document,
                metadata,
                existing_metadata
            ):

                duplicate_found = True

                existing_score = existing_metadata.get(
                    "_keyword_score", 0
                )

                new_score = metadata.get(
                    "_keyword_score", 0
                )

                if new_score > existing_score:
                    unique_results[index] = (
                        document, metadata, distance
                    )

                elif distance < existing_distance:
                    unique_results[index] = (
                        document, metadata, distance
                    )

                break

        if not duplicate_found:
            unique_results.append(
                (document, metadata, distance)
            )

    return unique_results


# STEP 7: Split text into chunks
def split_chunks(text, size=700, overlap=100):

    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Invalid chunk size or overlap.")

    text = " ".join(text.split())

    chunks = []
    start = 0

    while start < len(text):

        end = min(start + size, len(text))

        if end < len(text):
            sentence_end = text.rfind(". ", start, end)

            if sentence_end > start + size // 2:
                end = sentence_end + 1

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks


# STEP 8: Connect to ChromaDB
def get_chroma_collection():

    client = chromadb.PersistentClient(
        path=DB_PATH
    )

    return client.get_or_create_collection(
        name=COLLECTION_NAME
    )


# STEP 9: Process PDF
def process_pdf(file, collection):

    pdf_bytes = file.getvalue()

    file_hash = hashlib.sha256(
        pdf_bytes
    ).hexdigest()[:12]

    reader = PdfReader(
        io.BytesIO(pdf_bytes)
    )

    documents = []
    ids = []
    metadatas = []

    for page_number, page in enumerate(
        reader.pages, start=1
    ):

        text = page.extract_text() or ""

        if not text.strip():
            continue

        chunks = split_chunks(text)

        for chunk_number, chunk in enumerate(chunks):

            documents.append(chunk)

            ids.append(
                f"{file_hash}_page{page_number}_chunk{chunk_number}"
            )

            metadatas.append({
                "source": file.name,
                "file_hash": file_hash,
                "page": page_number,
                "chunk": chunk_number
            })

    if not documents:
        return 0

    collection.delete(
        where={"file_hash": file_hash}
    )

    collection.add(
        documents=documents,
        ids=ids,
        metadatas=metadatas
    )

    return len(documents)


# STEP 10: Main chatbot
def chat_page():

    st.header("Career RAG Chatbot")

    st.caption(
        "Upload multiple PDFs and ask questions across your documents."
    )

    uploaded_files = st.file_uploader(
        "Upload PDF documents",
        type=["pdf"],
        accept_multiple_files=True,
        key="rag_pdfs"
    )

    if st.button("Process Documents"):

        if not uploaded_files:
            st.warning("Please upload at least one PDF.")

        else:
            try:
                collection = get_chroma_collection()

                processed_sources = []
                total_chunks = 0

                progress = st.progress(0)

                for index, file in enumerate(uploaded_files):

                    st.info(f"Processing: {file.name}")

                    with st.spinner(
                        f"Processing {file.name}..."
                    ):
                        chunks_count = process_pdf(
                            file, collection
                        )

                    if chunks_count > 0:
                        processed_sources.append(file.name)
                        total_chunks += chunks_count

                    progress.progress(
                        (index + 1) / len(uploaded_files)
                    )

                st.session_state["rag_sources"] = list(
                    dict.fromkeys(processed_sources)
                )

                if processed_sources:
                    st.success(
                        f"Successfully processed "
                        f"{len(processed_sources)} PDF(s) "
                        f"and {total_chunks} chunks!"
                    )
                else:
                    st.warning(
                        "No readable text was found in the uploaded PDFs."
                    )

            except Exception as e:
                st.error(f"Document processing failed: {e}")

    st.divider()
    st.subheader("Ask Questions")

    sources = st.session_state.get("rag_sources", [])

    if sources:
        st.caption(
            f"Currently searching {len(sources)} processed PDF(s)."
        )

    question = st.text_input(
        "Enter your question about the uploaded documents"
    )

    st.caption(f"Question sent to search: {question}")

    if st.button("Ask AI"):

        if not question.strip():
            st.warning("Please enter a question.")
            return

        if not sources:
            st.warning(
                "Please upload and process PDF documents first."
            )
            return

        try:
            collection = get_chroma_collection()

            intent = classify_question_intent(question)
            comparison = is_comparison_question(question)
            target_terms = get_target_terms(question)

            with st.spinner(
                "Searching documents and generating answer..."
            ):

                all_retrieved_results = []

                # STEP 11: Semantic retrieval
                total_records = collection.count()

                if total_records > 0:

                    semantic_results = collection.query(
                        query_texts=[question],
                        n_results=min(total_records, 12),
                        where={"source": {"$in": sources}},
                        include=[
                            "documents",
                            "metadatas",
                            "distances"
                        ]
                    )

                    documents = semantic_results["documents"][0] or []
                    metadatas = semantic_results["metadatas"][0] or []
                    distances = semantic_results["distances"][0] or []
                    record_ids = semantic_results["ids"][0] or []

                    for document, metadata, distance, record_id in zip(
                        documents, metadatas, distances, record_ids
                    ):

                        metadata = dict(metadata or {})

                        metadata["page"] = recover_page_number(
                            metadata, record_id
                        )

                        if not passage_matches_intent(
                            document, intent, question
                        ):
                            continue

                        if target_terms and not comparison:
                            source_name = metadata.get(
                                "source", ""
                            )

                            if not any(
                                contains_term(source_name, term)
                                for term in target_terms
                            ):
                                continue

                        all_retrieved_results.append(
                            (document, metadata, distance)
                        )

                # STEP 12: Keyword retrieval
                keyword_results = keyword_search(
                    question, collection, sources
                )

                existing_documents = {
                    (metadata.get("source"), document)
                    for document, metadata, distance
                    in all_retrieved_results
                }

                for document, metadata, score in keyword_results:

                    document_key = (
                        metadata.get("source"), document
                    )

                    if document_key in existing_documents:

                        for (
                            existing_document,
                            existing_metadata,
                            existing_distance
                        ) in all_retrieved_results:

                            if (
                                existing_metadata.get("source"),
                                existing_document
                            ) == document_key:

                                existing_metadata["_keyword_match"] = True
                                existing_metadata["_keyword_score"] = score
                                break

                    else:
                        keyword_metadata = {
                            **metadata,
                            "_keyword_match": True,
                            "_keyword_score": score
                        }

                        all_retrieved_results.append(
                            (document, keyword_metadata, float("inf"))
                        )

                        existing_documents.add(document_key)

                # STEP 13: Remove duplicates
                all_retrieved_results = deduplicate_results(
                    all_retrieved_results
                )

                # STEP 14: Relevance filtering
                relevant_results = []

                for document, metadata, distance in all_retrieved_results:

                    keyword_match = metadata.get(
                        "_keyword_match", False
                    )

                    semantic_match = (
                        distance != float("inf")
                        and distance <= RELEVANCE_THRESHOLD
                    )

                    if keyword_match or semantic_match:
                        relevant_results.append(
                            (document, metadata, distance)
                        )

                # STEP 15: Rank results
                relevant_results.sort(
                    key=lambda item: (
                        -item[1].get("_keyword_score", 0),
                        item[2]
                    )
                )

                if comparison:

                    selected_results = []
                    source_counts = {}

                    for document, metadata, distance in relevant_results:

                        source = metadata.get("source", "Unknown")

                        if source_counts.get(source, 0) >= 2:
                            continue

                        selected_results.append(
                            (document, metadata, distance)
                        )

                        source_counts[source] = (
                            source_counts.get(source, 0) + 1
                        )

                    relevant_results = selected_results[:MAX_RESULTS]

                else:
                    relevant_results = relevant_results[:MAX_RESULTS]

                if not relevant_results:
                    st.warning(
                        "I could not find this information in the uploaded documents."
                    )
                    return

                # STEP 16: Display retrieved passages
                with st.expander(
                    "View Retrieved Document Passages and Distances"
                ):

                    for index, (
                        document, metadata, distance
                    ) in enumerate(relevant_results, start=1):

                        if metadata.get("_keyword_match", False):
                            status = "Relevant - Keyword Match"
                            distance_text = "Keyword match"
                        else:
                            status = "Relevant - Semantic Match"
                            distance_text = f"{distance:.4f}"

                        st.markdown(
                            f"**Result {index} - {status}**"
                        )

                        st.caption(
                            f"Source: {metadata.get('source', 'Unknown')} | "
                            f"Page: {metadata.get('page', 'Unknown')} | "
                            f"Distance: {distance_text}"
                        )

                        st.write(document)
                        st.divider()

                st.caption(
                    f"Question intent: {intent.title()} | "
                    f"Relevant chunks: {len(relevant_results)}"
                )

                # STEP 17: Build context
                context_parts = []

                for document, metadata, distance in relevant_results:

                    source_name = metadata.get(
                        "source", "Unknown"
                    )

                    page_number = metadata.get(
                        "page", "Unknown"
                    )

                    context_parts.append(
                        f"Source: {source_name}, "
                        f"Page: {page_number}\n{document}"
                    )

                context = "\n\n".join(context_parts)

                # STEP 18: Generate answer
                prompt = f"""
You are a document-based Career RAG assistant.

Answer the user's question using ONLY the context below.

STRICT RULES:
1. Do not use outside knowledge.
2. Do not invent facts, names, dates, amounts, or details.
3. If the answer is missing, reply exactly:
   "I could not find this information in the uploaded documents."
4. If the documents contain conflicting information, clearly mention it.
5. Do not assume personal information about the user.
6. Keep answers clear and concise.
7. Mention the source PDF filename and page number.
8. For comparison questions, compare information from every relevant document.
9. Do not claim to compare a document if its information is missing from the context.

DOCUMENT CONTEXT:
{context}

USER QUESTION:
{question}

ANSWER:
"""

                answer = ask_ai(prompt)

            st.subheader("AI Answer")
            st.markdown(answer)

        except Exception as e:
            st.error(f"Chat failed: {e}")
