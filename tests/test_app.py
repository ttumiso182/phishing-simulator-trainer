"""Run with: pytest. Uses a few made-up emails, so the real datasets are not needed."""
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def button(app, label):
    return next(b for b in app.button if b.label == label)


def open_quiz():
    app = AppTest.from_file(APP, default_timeout=30).run()
    return app.sidebar.radio[0].set_value("🎯 Take the Quiz").run()


@pytest.fixture
def emails(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    pd.DataFrame([
        ("Urgent", "Click here [login](http://bad.example) to confirm your password", 1),
        (None, "Claim your prize", 1),
        ("Meeting", "Notes from Tuesday are attached", 0),
        ("Lunch", None, 0),
    ], columns=["subject", "body", "label"]).to_csv(tmp_path / "data/CEAS_08.csv", index=False)
    monkeypatch.chdir(tmp_path)
    st.cache_data.clear()


@pytest.mark.parametrize("answer_correctly", [True, False])
def test_full_quiz_shows_feedback_and_scores(emails, answer_correctly):
    app = open_quiz()
    app = app.slider[0].set_value(5).run()
    app = button(app, "Start quiz").click().run()
    for number in range(5):
        truth = app.session_state.quiz[number]["is_phishing"]
        choice = "Yes" if truth == answer_correctly else "No"
        app.radio(key=f"answer_{number}").set_value(choice)
        app = button(app, "Submit answer").click().run()
        assert not app.exception
        assert len(app.success if answer_correctly else app.error) == 1
        app = button(app, "See result" if number == 4 else "Next question").click().run()
    assert ("5 out of 5" if answer_correctly else "0 out of 5") in app.subheader[0].value
    app = app.sidebar.radio[0].set_value("📊 My Scores").run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 1


def test_email_is_shown_as_plain_text(emails):
    app = button(open_quiz(), "Start quiz").click().run()
    assert app.code[0].value.startswith("Subject: ")
    assert not any("bad.example" in m.value for m in app.markdown)


def test_missing_data_gives_a_clear_message(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    st.cache_data.clear()
    app = open_quiz()
    assert "git lfs pull" in app.error[0].value


def test_unfetched_lfs_files_give_a_clear_message(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    (tmp_path / "data/Enron.csv").write_text("version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 1\n")
    monkeypatch.chdir(tmp_path)
    st.cache_data.clear()
    app = open_quiz()
    assert not app.exception
    assert "git lfs pull" in app.error[0].value
