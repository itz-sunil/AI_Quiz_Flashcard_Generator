import streamlit as st
import sqlite3
import json
import re
from google import genai

st.set_page_config(
    page_title="AI Study Buddy",
    page_icon="📚",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
.stApp {
    background-color: #f4f6fc;
}
.main-title {
    text-align: center;
    color: #344b91;
    font-size: 38px;
    font-weight: bold;
}
.subtitle {
    text-align: center;
    color: #666;
    margin-bottom: 25px;
}
.stButton button {
    background-color: #405de6;
    color: white;
    border-radius: 8px;
    border: none;
}
</style>
""", unsafe_allow_html=True)

# Database
conn = sqlite3.connect("study_history.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS study_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT,
    content_type TEXT,
    content TEXT
)
""")
conn.commit()

# Gemini API
api_key = st.secrets.get("GEMINI_API_KEY", "")

if not api_key:
    st.error("Gemini API key is missing. Configure it in Streamlit Secrets.")
    st.stop()

client = genai.Client(api_key=api_key)

# Header
st.markdown(
    '<div class="main-title">AI Study Buddy</div>',
    unsafe_allow_html=True
)
st.markdown(
    '<div class="subtitle">Create quizzes and flashcards with Artificial Intelligence</div>',
    unsafe_allow_html=True
)

# Session state
if "study_data" not in st.session_state:
    st.session_state.study_data = None

if "study_type" not in st.session_state:
    st.session_state.study_type = None

# Sidebar
st.sidebar.title("AI Study Buddy")
page = st.sidebar.radio(
    "Navigation",
    ["Generate Quiz", "Generate Flashcards", "Study History"]
)

def generate_ai_content(prompt):
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    result = response.text.strip()
    result = re.sub(r"^```(?:json)?\s*", "", result)
    result = re.sub(r"\s*```$", "", result)

    return json.loads(result)

def save_content(topic, content_type, data):
    cursor.execute(
        """INSERT INTO study_history
        (topic, content_type, content)
        VALUES (?, ?, ?)""",
        (topic, content_type, json.dumps(data))
    )
    conn.commit()

# Generate Quiz
if page == "Generate Quiz":

    st.header("Create Your AI Quiz")

    topic = st.text_input(
        "Enter a topic",
        placeholder="Example: Artificial Intelligence"
    )

    difficulty = st.selectbox(
        "Select Difficulty",
        ["Easy", "Medium", "Hard"]
    )

    if st.button("Generate Quiz"):

        if topic.strip():
            prompt = f"""
            Create 5 multiple choice questions about {topic}.
            Difficulty: {difficulty}.

            Return ONLY valid JSON in this format:
            {{
              "questions": [
                {{
                  "question": "Question text",
                  "options": ["Option A", "Option B", "Option C", "Option D"],
                  "answer": "Correct option exactly as written",
                  "explanation": "Short explanation"
                }}
              ]
            }}
            """

            try:
                with st.spinner("Creating your quiz..."):
                    data = generate_ai_content(prompt)

                if not data.get("questions"):
                    raise ValueError("No questions were generated.")

                st.session_state.study_data = data
                st.session_state.study_type = "Quiz"
                st.session_state.quiz_topic = topic

            except Exception as e:
                st.error(f"Unable to generate quiz: {e}")

        else:
            st.warning("Please enter a topic.")

    if (
        st.session_state.study_type == "Quiz"
        and st.session_state.study_data
    ):
        st.subheader("Your Generated Quiz")

        for i, question in enumerate(
            st.session_state.study_data["questions"]
        ):
            st.markdown(f"**Q{i + 1}. {question['question']}**")

            st.radio(
                "Choose your answer:",
                question["options"],
                key=f"quiz_answer_{i}"
            )

            with st.expander("Show Answer"):
                st.write("Correct answer:", question["answer"])
                st.write("Explanation:", question["explanation"])

        if st.button("Save Quiz"):
            save_content(
                st.session_state.quiz_topic,
                "Quiz",
                st.session_state.study_data
            )
            st.success("Quiz saved successfully!")

# Generate Flashcards
elif page == "Generate Flashcards":

    st.header("Create AI Flashcards")

    topic = st.text_input(
        "Enter a study topic",
        placeholder="Example: Machine Learning"
    )

    if st.button("Generate Flashcards"):

        if topic.strip():
            prompt = f"""
            Create 5 educational flashcards about {topic}.

            Return ONLY valid JSON in this format:
            {{
              "flashcards": [
                {{
                  "front": "Question or term",
                  "back": "Answer or explanation"
                }}
              ]
            }}
            """

            try:
                with st.spinner("Creating your flashcards..."):
                    data = generate_ai_content(prompt)

                if not data.get("flashcards"):
                    raise ValueError("No flashcards were generated.")

                st.session_state.study_data = data
                st.session_state.study_type = "Flashcards"
                st.session_state.flashcard_topic = topic

            except Exception as e:
                st.error(f"Unable to generate flashcards: {e}")

        else:
            st.warning("Please enter a topic.")

    if (
        st.session_state.study_type == "Flashcards"
        and st.session_state.study_data
    ):
        st.subheader("Your Flashcards")

        for i, card in enumerate(
            st.session_state.study_data["flashcards"]
        ):
            with st.expander(f"Flashcard {i + 1}: {card['front']}"):
                st.write(card["back"])

        if st.button("Save Flashcards"):
            save_content(
                st.session_state.flashcard_topic,
                "Flashcards",
                st.session_state.study_data
            )
            st.success("Flashcards saved successfully!")

# Study History
elif page == "Study History":

    st.header("Your Study History")

    cursor.execute(
        "SELECT * FROM study_history ORDER BY id DESC"
    )
    records = cursor.fetchall()

    if records:
        for record in records:
            with st.expander(
                f"{record[1]} - {record[2]} #{record[0]}"
            ):
                st.json(json.loads(record[3]))

                if st.button("Delete", key=f"delete_{record[0]}"):
                    cursor.execute(
                        "DELETE FROM study_history WHERE id = ?",
                        (record[0],)
                    )
                    conn.commit()
                    st.success("Record deleted!")
                    st.rerun()
    else:
        st.info("No study history available yet.")

conn.close()
