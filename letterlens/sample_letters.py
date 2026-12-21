"""The text of the made-up SAMPLE letters (also drawn as images by make_samples.py).

All names, numbers and organisations are invented for testing.
"""

PAYMENT = [
    ("SAMPLE TOWN COUNCIL", "h1"), ("Blk 123 Sample Avenue 4 #01-01 Singapore 560123", ""), ("", ""),
    ("12 December 2026", ""), ("", ""),
    ("Mr Tan Ah Kow", ""), ("NRIC: S1234567D", ""),
    ("Blk 456 Sample Street 7 #08-12 Singapore 560456", ""), ("", ""),
    ("REMINDER: OUTSTANDING SERVICE AND CONSERVANCY CHARGES", "h2"), ("", ""),
    ("Account No: 4567-0812-3", ""), ("", ""),
    ("Dear Sir/Madam,", ""), ("", ""),
    ("Our records show that the Service and Conservancy Charges (S&CC) for", ""),
    ("your flat amounting to $186.40 for the months of October and November", ""),
    ("2026 remain outstanding.", ""), ("", ""),
    ("Please make full payment by 15 January 2027 to avoid further action.", ""),
    ("You may pay via GIRO, the AXS app or AXS stations, or at our office.", ""), ("", ""),
    ("If you are facing financial difficulties, please contact us at", ""),
    ("6123 4567 so that we can discuss a suitable instalment plan.", ""), ("", ""),
    ("Please disregard this letter if payment has been made.", ""), ("", ""),
    ("Yours faithfully,", ""), ("Finance Department", ""), ("Sample Town Council", ""),
]

SCAM = [
    ("SINGAPORE TAX & CUSTOMS BUREAU", "h1"), ("", ""), ("FINAL NOTICE - URGENT", "h2"), ("", ""),
    ("Dear Taxpayer,", ""), ("", ""),
    ("Our systems detected an unpaid tax penalty of $2,480.00 under your name.", ""),
    ("If not paid within 24 HOURS, a WARRANT OF ARREST will be issued and", ""),
    ("your bank accounts will be frozen.", ""), ("", ""),
    ("To avoid arrest, pay immediately by transferring to the officer account", ""),
    ("below, or by buying Google Play gift cards and sending the codes to us.", ""), ("", ""),
    ("Bank transfer: DBS 012-345678-9 (Mr Lim, Collection Officer)", ""),
    ("Verify your identity here: www.sg-tax-refund.xyz/verify", ""),
    ("Please also provide your Singpass password and OTP to our officer.", ""), ("", ""),
    ("Do not tell anyone about this case.", ""),
]

APPOINTMENT = [
    ("SAMPLE POLYCLINIC", "h1"), ("10 Sample Road Singapore 570010", ""), ("", ""),
    ("16 December 2026", ""), ("", ""),
    ("Mdm Siti Aminah", ""), ("NRIC: T0123456G", ""), ("", ""),
    ("APPOINTMENT LETTER", "h2"), ("", ""),
    ("Dear Mdm Siti Aminah,", ""), ("", ""),
    ("Your appointment for a blood test and doctor review is on", ""),
    ("8 January 2027 at 9.30 am at Sample Polyclinic, Level 2, Room 5.", ""), ("", ""),
    ("Please do not eat or drink anything except plain water for", ""),
    ("10 hours before your blood test.", ""), ("", ""),
    ("Please bring this letter, your NRIC and your current medicines.", ""), ("", ""),
    ("If you cannot attend, please call 6234 5678 at least 3 working days", ""),
    ("before your appointment to change the date.", ""), ("", ""),
    ("Yours sincerely,", ""), ("Patient Services", ""), ("Sample Polyclinic", ""),
]

SAMPLES = {
    "payment": {"lines": PAYMENT, "file": "sample_letter.png"},
    "scam": {"lines": SCAM, "file": "sample_scam_letter.png"},
    "appointment": {"lines": APPOINTMENT, "file": "sample_appointment_letter.pdf"},
}


def text(name: str) -> str:
    return "\n".join(line for line, _ in SAMPLES[name]["lines"])
