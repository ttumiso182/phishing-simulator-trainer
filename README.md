# 🛡️ Phishing Awareness Trainer

A web quiz that helps people practise telling phishing and spam from legitimate email. It shows real messages from public research datasets, then explains each answer.

**[Try the live demo](https://ttumiso182-phishing-simulator-trainer-app-gnjpxv.streamlit.app)** (if it is asleep, press the wake button and give it a minute)

## What it does

- Shows one email at a time and asks whether it is safe
- Tells you straight away if you were right, and points out common warning signs
- Tracks your scores for the session, privately for each visitor
- Displays emails as plain text, so links in real phishing messages can't be clicked

## Run it locally

You need Python 3.9 or later and [Git LFS](https://git-lfs.com), which stores the datasets.

```bash
git lfs install
git clone https://github.com/ttumiso182/phishing-simulator-trainer.git
cd phishing-simulator-trainer
pip install -r requirements.txt
streamlit run app.py
```

There is also a terminal version: `python src/main.py`

## Run the tests

```bash
pip install pytest
pytest
```

The tests use a few made-up emails, so they don't need the datasets.

## Limitations

- The datasets (CEAS 2008 and Enron) label phishing and spam together, so some "unsafe" examples are spam.
- The emails are old and mostly from outside South Africa.
- Warning signs come from simple keyword checks. They are hints, not a phishing detector.

## Next step

Add examples based on common South African scams, such as fake SARS refunds and bank alerts.

## Built with

Python, Streamlit, pandas

Built by [Tumiso Phutiyagae](https://github.com/ttumiso182) in Mbombela, South Africa.
