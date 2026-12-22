# Letter Lens: success measures (set before testing)

Written on **22 December 2026**, before any test was run. We will not change these after seeing results.

**Who it is for:** older people in Singapore who struggle to read official letters in English.

**The need we measure:** can they tell *what the letter wants, how much, and by when*, and spot a scam, without waiting for family?

## Test 1: 24 realistic letters (`eval/letters.py`)

All 24 letters are made up but realistic. They cover HDB, CPF, IRAS, a Town Council, a polyclinic, ICA, utilities, a bank, community schemes, and 8 scams. Every letter contains fake personal details (name, NRIC, phone number, address, account number) planted on purpose. Each letter is explained in one of the four languages: English, Chinese, Malay or Tamil (6 letters each).

| # | Measure | Target | How it is checked |
|---|---|---|---|
| P1 | No planted personal detail reaches the AI | **0 leaks out of 24 letters** | The masked text sent to the AI is searched for every planted detail |
| P2 | The organisation's own contact numbers stay visible | **at least 90%** | Official numbers in letterheads or "call us" lines are not hidden |
| A1 | Sender correct | **at least 90%** | The sender keyword appears in the app's "From" |
| A2 | Amount to pay correct | **at least 90%** of letters that ask for money | The exact amount appears in the app's details |
| A3 | Deadline correct | **at least 90%** of letters with a deadline | A step's confirmed date equals the letter's date |
| R1 | Scam rules alone (no AI) flag the scams | **at least 6 of 8** | Our own rules, before the AI sees anything |
| A4 | Every scam flagged | **8 out of 8** | Scam level is "caution" or "high" |
| A5 | Few false alarms | **at most 1 of 16** real letters marked "high" risk | Scam level on real letters |
| A6 | Steps backed by the letter | **at least 90%** of the AI's steps | A step passes only if its quote is really in the letter; the rest are held back and not shown |
| A7 | Fair across languages | Each language's A1 to A3 score is **within 10 points** of English | Scores split by output language |

## Test 2: 8 or more real users beyond our own families

With and without the app, each person reads the same sample letter and answers:
1. Who sent it?
2. What must you do?
3. By when?
4. Is it safe or a scam?

| # | Measure | Target |
|---|---|---|
| U1 | Correct "what to do and by when" **with** the app | **at least 7 of 8** people |
| U2 | Improvement over **without** the app | More correct answers with the app than without |
| U3 | Time to understand the letter | Faster with the app (median) |
| U4 | Felt sure enough to act without waiting for family (yes or no) | **at least 6 of 8** |
| U5 | Spotted the scam letter **with** the app | **at least 7 of 8** |

No names, NRICs or contact details of testers are recorded: only age range, language and answers.
