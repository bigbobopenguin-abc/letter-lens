# Letter Lens

Take a photo of a letter. Letter Lens explains it simply in **English, 中文, Bahasa Melayu or தமிழ்**.
Built for older Singaporeans who find official English hard, starting with our own grandpa and father.
YAI Singapore Youth AI Hackathon, Quest 3 (AI for Good).

## What it does

- **What this letter means:** 2-4 simple sentences in your language.
- **What you need to do:** each action with its deadline and amount, plus a button to add a calendar reminder (3 days before).
- **Is this letter real?** A scam check: warning signs such as threats, gift-card payment, requests for passwords or OTPs, and links that are not on gov.sg.
- **How to do it on your phone:** simple general steps.
- **Read aloud** using the phone's own voice, **bigger text**, and **send to my family on WhatsApp**.

## Safety rules (checked in code, not just asked for)

| Rule | How |
|---|---|
| No made-up actions, dates or amounts | Every action, fact and contact must quote the letter's own words. Anything that can't be found in the letter is removed and listed under "Show where this came from". |
| No full NRIC on screen | NRIC/FIN numbers are masked (S****567D) everywhere. |
| Odd links flagged | A plain rule lists links that are not gov.sg and raises the scam risk. |
| Photos not saved | Photos are only sent to Claude to read; nothing is stored. |
| Not advice | Letter Lens explains letters. It never tells you to pay or click; it says to call the number printed on the letter or visit ServiceSG. |

## Run it

```bash
pip install -r requirements.txt
```

```bash
ant auth login   # or set ANTHROPIC_API_KEY
```

```bash
streamlit run app.py
```

Open it on a phone on the same Wi-Fi using the "Network URL" Streamlit prints. The camera needs HTTPS on most phones, so if the camera does not open, use the upload button to choose a photo instead.

Run the offline safety tests (no API key needed):

```bash
python3 test_lens.py
```

## Files

| File | What it does |
|---|---|
| `app.py` | The phone-friendly web page, with screen text in 4 languages |
| `lens.py` | Reads the photo with Claude and runs the safety checks |
| `samples/` | Two made-up SAMPLE letters: a normal reminder and a scam |
| `make_samples.py` | Draws the sample letters |
| `test_lens.py` | Offline tests for the safety checks |

## Choosing the model

Letter Lens uses **Claude Sonnet 5.5 at medium effort** by default. To try another model, add these to
Streamlit secrets (or set them as environment variables). No code change needed:

```toml
LETTER_LENS_MODEL = "claude-sonnet-5-5"   # or "claude-opus-5-5", "claude-haiku-5-5"
LETTER_LENS_EFFORT = "medium"             # or "low", "high"
```

The bottom of each result shows "Read by ..." with the model that answered. Re-run the accuracy
test after changing models.

## Before testing with users

- Ask a native speaker to check the Chinese, Malay and Tamil screen text in `app.py`, and some explanations.
- Cover NRIC and addresses on real letters you collect for testing.
