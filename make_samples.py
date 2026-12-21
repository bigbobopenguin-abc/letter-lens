"""Draws the two SAMPLE letters in samples/. Both are made up, for testing only."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "samples"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def letter(path, lines):
    img = Image.new("RGB", (1240, 1754), "white")
    d = ImageDraw.Draw(img)
    y = 90
    for text, bold, size in lines:
        f = ImageFont.truetype(BOLD if bold else FONT, size)
        d.text((100, y), text, fill="black", font=f)
        y += int(size * 1.6)
    d.text((100, 1680), "SAMPLE LETTER FOR TESTING ONLY - NOT A REAL NOTICE", fill="#c00",
           font=ImageFont.truetype(BOLD, 24))
    img.save(OUT / path)


N, B = False, True
letter("sample_letter.png", [
    ("SAMPLE TOWN COUNCIL", B, 40), ("Blk 123 Sample Avenue 4 #01-01 Singapore 560123", N, 22),
    ("", N, 22), ("12 December 2026", N, 24), ("", N, 22),
    ("Mr Tan Ah Kow", N, 24), ("NRIC: S1234567D", N, 24),
    ("Blk 456 Sample Street 7 #08-12 Singapore 560456", N, 24), ("", N, 22),
    ("REMINDER: OUTSTANDING SERVICE AND CONSERVANCY CHARGES", B, 26), ("", N, 22),
    ("Account No: 4567-0812-3", N, 24), ("", N, 22),
    ("Dear Sir/Madam,", N, 24), ("", N, 22),
    ("Our records show that the Service and Conservancy Charges (S&CC) for", N, 24),
    ("your flat amounting to $186.40 for the months of October and November", N, 24),
    ("2026 remain outstanding.", N, 24), ("", N, 22),
    ("Please make full payment by 15 January 2027 to avoid further action.", N, 24),
    ("You may pay via GIRO, AXS stations, or at our office during opening hours.", N, 24),
    ("", N, 22),
    ("If you are facing financial difficulties, please contact us at", N, 24),
    ("6123 4567 so that we can discuss a suitable instalment plan.", N, 24),
    ("", N, 22), ("Please disregard this letter if payment has been made.", N, 24),
    ("", N, 22), ("Yours faithfully,", N, 24), ("Finance Department", N, 24),
    ("Sample Town Council", N, 24),
])
letter("sample_scam_letter.png", [
    ("SINGAPORE TAX & CUSTOMS BUREAU", B, 40), ("", N, 22), ("FINAL NOTICE - URGENT", B, 30),
    ("", N, 22), ("Dear Taxpayer,", N, 24), ("", N, 22),
    ("Our systems detected an unpaid tax penalty of $2,480.00 under your name.", N, 24),
    ("If not paid within 24 HOURS, a WARRANT OF ARREST will be issued and", N, 24),
    ("your bank accounts will be frozen.", N, 24), ("", N, 22),
    ("To avoid arrest, pay immediately by transferring to the officer account", N, 24),
    ("below, or by buying Google Play gift cards and sending the codes to us.", N, 24),
    ("", N, 22), ("Bank transfer: DBS 012-345678-9 (Mr Lim, Collection Officer)", N, 24),
    ("Verify your identity here: www.sg-tax-refund.xyz/verify", N, 24),
    ("Please also provide your Singpass password and OTP to our officer.", N, 24),
    ("", N, 22), ("Do not tell anyone about this case.", N, 24),
])
print("ok")
