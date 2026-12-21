# Letter Lens

Letter Lens helps older people understand official letters (bills, government notices, appointments) in **English, 中文, Bahasa Melayu and தமிழ்**.
Take a photo or upload a PDF. Letter Lens explains what the letter says, shows the exact sentence each answer comes from, and builds a to-do list.
It also gives phone walkthroughs, flags possible scams, tracks deadlines, and lets you share a safe summary with family.

Built for the YAI Singapore Youth AI Hackathon (Quest 3: AI for Good).

## Run it

```bash
pip install -r requirements.txt
sudo apt install tesseract-ocr tesseract-ocr-chi-sim tesseract-ocr-msa tesseract-ocr-tam   # Windows: install Tesseract from UB Mannheim
streamlit run app.py
```

The first visit opens a short setup (language, text size, reading speed, save your private link), which can be redone from Settings.

Without an `ANTHROPIC_API_KEY`, the app runs in **demo mode**. The three sample letters show ready-made, clearly labelled example results. Your own letters are still read and masked locally, but they are not explained.

Settings (environment variables or Streamlit Cloud *Secrets*):

| Name | Default | What it does |
|---|---|---|
| `ANTHROPIC_API_KEY` | none | Turns on real AI explanations |
| `LETTER_LENS_MODEL` | `claude-sonnet-5-5` | Model |
| `LETTER_LENS_EFFORT` | `medium` | Effort level |
| `DATABASE_URL` | none | Online Postgres (Supabase) so letters survive restarts. Unset: local SQLite file |
| `LETTER_LENS_DATA` | `./data` | Where the local SQLite file is stored |

**Streamlit Community Cloud:** `packages.txt` installs Tesseract. File watching is off (`.streamlit/config.toml`), so **reboot the app after every push**.

### Keeping letters across restarts (Supabase)

Without `DATABASE_URL`, data is a SQLite file, and Streamlit Cloud wipes it when the app restarts or sleeps.

1. Go to supabase.com and create a **New project**.
   - Use a password of letters and digits only. Symbols like `@` or `#` would break the link.
   - Pick a region close to Streamlit Cloud's servers (US East) so pages stay fast.
2. Press **Connect** and copy the **Session pooler** URI. The "Direct connection" doesn't work from Streamlit Cloud. Put your password in place of `[YOUR-PASSWORD]`.
3. In Streamlit Cloud, open the app's **Settings → Secrets** and add a line: `DATABASE_URL = "postgresql://postgres.xxxx:PASSWORD@aws-0-....pooler.supabase.com:5432/postgres"`. Save, then reboot the app.

The app creates its own tables (`ll_spaces`, `ll_letters`, `ll_members`, `ll_shares`, `ll_activity`). It turns on row-level security and blocks Supabase's public `anon` and `authenticated` roles, so the project's public API key can't read them. Only masked text and results are stored, never photos.

Free Supabase projects pause after about a week with no activity. Un-pause from the Supabase dashboard.

## Privacy pipeline (runs before every AI request)

1. **Upload**: the photo or PDF is kept in memory only and never saved.
2. **OCR on the server**: the PDF text layer is used if there is one, otherwise Tesseract. The image is then thrown away.
3. **Local PII detection** (`letterlens/pii.py`) finds NRIC/FIN, names, home addresses, phones, emails, bank and card numbers, account and reference numbers, dates of birth and passport numbers.
   - The official letterhead address and the "contact us" numbers are kept.
   - Amounts, dates, organisation names and instructions are kept.
4. **Masking** replaces each found item with a placeholder such as `[NAME-1]` or `[NRIC-1]`. The same value always gets the same placeholder.
5. **Review stop**: if anything is *uncertain* (a garbled ID, a possible name, low OCR confidence), nothing is sent until the person reviews it.
6. **Guard**: `pii.guard()` runs inside the only function that calls the AI (`analysis._call`). It detects again and refuses to send if anything is still uncertain. Re-explaining in another language goes through the same guard.
7. **Read aloud** uses the device's own voice. Only if the device has no voice for the language, the text being read (explanation text, personal details already hidden) goes to Google's online text-to-speech (via `gTTS`) to make the audio.
8. Only masked **text** is sent, never the image. Evidence quotes come from the masked text. Real values stay in the browser session only, so the "show me how" steps can reveal them if asked.

## Trust features

- Every answer is tagged *From the letter*, *Explained*, *General advice* or *Not stated in the letter*. Each tag is checked against the letter text, and **Show in letter** highlights the sentence.
- Anything the AI says that the letter doesn't support, such as an amount that isn't in the letter, goes under *Needs checking*.
- A deadline is only "confirmed" when its words are in the letter and parse to the same date.
- Scam check: local rules (OTP requests, odd payment methods, short links, urgency, gov-sounding sender with a non-gov link) are combined with the AI's view, and the more serious level wins. The app never says a letter is "definitely genuine".

## Project layout

```
app.py                navigation + page shell
views/                one file per page (welcome, dashboard, upload, analysis, plan, guide, calendar, family, shared, settings)
letterlens/           ocr, pii, analysis, evidence, safety, deadlines, guides, family, storage, i18n, ui
samples/              sample letters (made by make_samples.py; all names and numbers are fake)
tests/                pytest suite
```

## Tests

```bash
python -m pytest -q tests
```

To run the same tests against Postgres, set `DATABASE_URL` to a test database first.

## Not done yet

- Automatic SMS/WhatsApp reminders need a messaging service. For now, reminders are calendar (.ics) alarms plus WhatsApp share links.
- No voice commands. Read-aloud uses the device's voices and falls back to Google's online voice (gTTS, an unofficial free service that could change) when a device has none.
- Translations need checking by native speakers.
- OCR is weaker on blurry photos and on Chinese and Tamil handwriting or small print. The review step is the safety net.
- Not legal or financial advice. Always check with the organisation using the contact details printed on the letter.
