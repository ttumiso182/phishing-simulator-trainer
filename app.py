import random
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_FILES = ["data/CEAS_08.csv", "data/Enron.csv"]
MAX_BODY_CHARS = 550
PAGES = ["🏠 Home", "🎯 Take the Quiz", "📊 My Scores", "ℹ️ About"]

st.set_page_config(page_title="Phishing Trainer SA", page_icon="🛡️", layout="centered")


# ====================== DATA ======================
@st.cache_data
def load_data():
    """Return (unsafe, legitimate) emails. In the datasets, label 1 = phishing or spam."""
    frames = []
    for file in DATA_FILES:
        if not Path(file).exists():
            continue
        df = pd.read_csv(file, encoding="latin1", on_bad_lines="skip")
        if {"subject", "body", "label"} <= set(df.columns):
            frames.append(df[["subject", "body", "label"]])
    if not frames:
        return [], []

    emails = pd.concat(frames, ignore_index=True)
    # Some emails have no subject or no body. Keep only those we can show in full.
    emails = emails.dropna(subset=["subject", "body"])
    emails = emails[emails["body"].str.strip() != ""]
    is_unsafe = pd.to_numeric(emails["label"], errors="coerce") == 1
    columns = ["subject", "body"]
    return (
        emails.loc[is_unsafe, columns].to_dict("records"),
        emails.loc[~is_unsafe, columns].to_dict("records"),
    )


def get_red_flags(subject, body):
    """Simple keyword hints. They support the answer but do not decide it."""
    text = f"{subject} {body}".lower()
    checks = [
        ("🚨 Urgent or threatening language",
         ["urgent", "immediately", "suspended", "locked", "verify now"]),
        ("🔗 Pushes you to click or log in",
         ["click here", "update your", "confirm your", "login", "log in"]),
        ("💰 Mentions sensitive information",
         ["password", "bank details", "card number"]),
        ("🎁 Sounds too good to be true",
         ["winner", "prize", "refund"]),
    ]
    return [label for label, words in checks if any(word in text for word in words)]


# ====================== QUIZ STATE ======================
def start_quiz():
    state = st.session_state
    state.quiz = []
    for _ in range(state.get("question_count", 8)):
        is_phishing = random.choice([True, False])
        email = random.choice(unsafe_emails if is_phishing else legitimate_emails)
        state.quiz.append({**email, "is_phishing": is_phishing})
    state.position = 0
    state.score = 0
    state.last_answer = None


def submit_answer():
    state = st.session_state
    if state.last_answer is not None:
        return
    said_phishing = state[f"answer_{state.position}"] == "Yes"
    correct = said_phishing == state.quiz[state.position]["is_phishing"]
    state.score += int(correct)
    state.last_answer = correct


def next_question():
    state = st.session_state
    if state.last_answer is None:
        return
    state.position += 1
    state.last_answer = None
    if state.position == len(state.quiz):
        state.history.append({
            "Attempt": len(state.history) + 1,
            "Finished (UTC)": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "Score": state.score,
            "Questions": len(state.quiz),
            "Percent": round(100 * state.score / len(state.quiz)),
        })


def end_quiz():
    st.session_state.quiz = None


unsafe_emails, legitimate_emails = load_data()
st.session_state.setdefault("quiz", None)
st.session_state.setdefault("history", [])


# ====================== PAGES ======================
def show_home():
    st.title("🛡️ Phishing Awareness Trainer")
    st.write("Practise telling unsafe emails from legitimate ones, using real messages "
             "from public research datasets.")
    st.info("Open **Take the Quiz** in the menu to begin.")


def show_question():
    state = st.session_state
    total = len(state.quiz)
    email = state.quiz[state.position]
    answered = state.last_answer is not None

    st.progress((state.position + int(answered)) / total)
    st.caption(f"Question {state.position + 1} of {total} · Score {state.score}")

    # Shown as plain text so that links in real phishing emails cannot be clicked.
    body = email["body"].strip()
    if len(body) > MAX_BODY_CHARS:
        body = body[:MAX_BODY_CHARS] + "…"
    st.code(f"Subject: {email['subject']}\n\n{body}", language=None, wrap_lines=True)

    st.radio("Is this email phishing or spam?", ["Yes", "No"],
             key=f"answer_{state.position}", disabled=answered, horizontal=True)

    if not answered:
        st.button("Submit answer", type="primary", on_click=submit_answer)
    else:
        truth = "phishing or spam" if email["is_phishing"] else "legitimate"
        if state.last_answer:
            st.success(f"Correct. This email is {truth}.")
        else:
            st.error(f"Not quite. This email is {truth}.")

        flags = get_red_flags(email["subject"], email["body"])
        if flags and email["is_phishing"]:
            st.write("**Warning signs in this email:**")
        elif flags:
            st.write("**It contains wording that can look suspicious, but it is legitimate:**")
        elif email["is_phishing"]:
            st.write("None of the common warning words appear here. "
                     "Check the sender and any links before trusting an email.")
        for flag in flags:
            st.write(f"- {flag}")

        is_last = state.position + 1 == total
        st.button("See result" if is_last else "Next question",
                  type="primary", on_click=next_question)

    st.button("Quit quiz", on_click=end_quiz)


def show_result():
    result = st.session_state.history[-1]
    st.subheader(f"You scored {result['Score']} out of {result['Questions']} ({result['Percent']}%)")
    if result["Percent"] >= 90:
        st.success("Excellent. You are hard to fool.")
    elif result["Percent"] >= 70:
        st.info("Good work. A little more practice will sharpen your eye.")
    else:
        st.warning("These are tricky. Try again and watch for the warning signs.")
    st.button("Start a new quiz", type="primary", on_click=end_quiz)


def show_quiz():
    st.title("🎯 Phishing Awareness Quiz")
    state = st.session_state
    if not unsafe_emails or not legitimate_emails:
        st.error("The email datasets could not be loaded. If you cloned this project, "
                 "run `git lfs pull` and restart the app.")
    elif state.quiz is None:
        st.slider("Number of questions", 5, 15, 8, key="question_count")
        st.button("Start quiz", type="primary", on_click=start_quiz)
    elif state.position < len(state.quiz):
        show_question()
    else:
        show_result()


def show_scores():
    st.title("📊 My Scores")
    history = st.session_state.history
    if not history:
        st.info("Finish a quiz to see your scores here.")
        return
    df = pd.DataFrame(history).set_index("Attempt")
    st.dataframe(df)
    if len(df) > 1:
        st.line_chart(df["Percent"])
    st.caption("Scores are private to you and clear when you close or refresh the page.")


def show_about():
    st.title("ℹ️ About")
    st.write("Built by Tumiso Phutiyagae in Mbombela, South Africa, with Python and Streamlit.")
    st.write("The emails come from the public CEAS 2008 and Enron datasets. Their labels group "
             "phishing and spam together, so some 'unsafe' examples are spam.")


st.sidebar.title("🛡️ Phishing Trainer")
page = st.sidebar.radio("Go to", PAGES)
dict(zip(PAGES, [show_home, show_quiz, show_scores, show_about]))[page]()
