# Testing Letter Lens on 24 realistic letters

- `MEASURES.md`: what counts as success, written before testing (22 Dec 2026).
- `letters.py`: 24 made-up letters (16 real, 8 scams) with fake personal details planted on purpose, and the right answers written down.
- `run.py`: runs every letter through the same code the app uses and scores it.
- `results.md` / `results.csv`: the latest results.

## Run it

Privacy and scam-rule checks (no key needed):

    python -m eval.run

Full test with the AI (needs your own key; run it on your own computer, never paste the key anywhere):

    python -m eval.run --ai

## What the first run found (22 Dec 2026), and what we fixed

| Problem found | Why it happened | Fix |
|---|---|---|
| A scam letter's home address reached the AI | The letter had a date in its body, so everything above it was treated as the organisation's letterhead | The letterhead now always ends at "Dear ..." |
| Hotlines such as 1800 356 8300 came out as "[NUMBER-1] 8300" | 1800 numbers were not recognised, and a full stop after a number confused the check | 1800 numbers are kept (they always belong to an organisation); a full stop after a number is allowed |
| "Speak to our social worker at 6222 3322" was hidden | "speak to" was not counted as a contact sentence | Added "speak to" and "talk to" |
| 3 of 16 real letters got a scam warning | chas.sg and Parking.sg are official but don't end in gov.sg; the label "Card Number:" looked like a request | A short list of official non-gov.sg sites; printed labels are not requests |

After the fixes: 0 leaks, 16/16 organisation contacts kept, 8/8 scams flagged by the rules, and 0/16 real letters flagged. Each fix has an automatic test in `tests/`.

## Limits of this test

The letters are typed text, so photo-reading (OCR) mistakes are not tested here. They were written by us, so real letters may look different. That is why we also test with real people (Test 2 in MEASURES.md).
