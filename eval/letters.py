"""24 realistic test letters for Letter Lens, with the right answers written down in advance.

Every letter is made up. Names, NRICs, phone numbers, addresses and account numbers are fake
and planted on purpose, to check that none of them reach the AI. The organisation phone
numbers are the real public ones (see letterlens/official.py), so they should stay visible.

Fields:
  id, kind ("real" or "scam"), lang (language the explanation is asked for),
  text, planted (personal details that must never reach the AI),
  official (organisation contacts that should stay visible),
  sender (any of these words in the app's "From" counts as correct),
  amount (exact amount to pay, or None), deadline (ISO date, or None).
"""

LANGS = ["en", "zh", "ms", "ta"]

L = []


def letter(id, kind, text, planted, sender, amount=None, deadline=None, official=()):
    L.append({"id": id, "kind": kind, "lang": LANGS[len(L) % 4], "text": text.strip("\n"),
              "planted": list(planted), "official": list(official), "sender": list(sender),
              "amount": amount, "deadline": deadline})


# ------------------------------------------------------------------ real letters (16)

letter("R01-town-council", "real", """
ANG MO KIO TOWN COUNCIL
Blk 723 Ang Mo Kio Ave 8 #01-4136 Singapore 560723
Tel: 6458 7633

10 December 2026

Mdm Lim Siew Mei
Blk 412 Ang Mo Kio Ave 10 #07-1192
Singapore 560412

Dear Mdm Lim Siew Mei,

REMINDER: OUTSTANDING SERVICE AND CONSERVANCY CHARGES (S&CC)
Account No: 412-07119-2

Our records show that your S&CC account is in arrears. The outstanding amount is $186.40.

Please pay the full amount by 15 January 2027 using AXS, internet banking or at our office.
If payment is not received, we may take legal action to recover the arrears.

If you have already paid, please ignore this letter. For enquiries, please call us at 6458 7633.

Yours faithfully,
Finance Department
Ang Mo Kio Town Council
""", ["Lim Siew Mei", "412-07119-2", "Blk 412 Ang Mo Kio Ave 10", "560412"],
    ["Town Council"], "$186.40", "2027-01-15", ["6458 7633"])

letter("R02-hdb-parking", "real", """
HOUSING & DEVELOPMENT BOARD
480 Lorong 6 Toa Payoh, HDB Hub, Singapore 310480

5 December 2026

Mr Tan Ah Kow
Blk 18 Toa Payoh Lorong 7 #11-205
Singapore 310018

Dear Mr Tan Ah Kow,

RENEWAL OF SEASON PARKING
Vehicle: SGX 1234 K
Customer No: 88341207

Your season parking ticket will expire on 31 January 2027.
To continue parking, please renew and pay $110.00 for the next month by 31 January 2027.
You may renew online at www.hdb.gov.sg or through the Parking.sg app.

For enquiries, call us at 6490 1111.

Yours sincerely,
Car Parks Department
Housing & Development Board
""", ["Tan Ah Kow", "88341207", "Blk 18 Toa Payoh Lorong 7", "310018"],
    ["Housing", "HDB"], "$110.00", "2027-01-31", ["6490 1111"])

letter("R03-iras-income-tax", "real", """
INLAND REVENUE AUTHORITY OF SINGAPORE
55 Newton Road, Revenue House, Singapore 307987

NOTICE OF ASSESSMENT (INDIVIDUAL)
Year of Assessment 2026
Date of Notice: 18 December 2026

Mr Rajendran Kumar
NRIC: S5512345J
33 Jalan Bukit Merah
Singapore 150033

Dear Mr Rajendran Kumar,

Tax payable: $1,245.60

Please pay the tax payable by 20 January 2027 (within one month from the date of this notice).
You can pay by GIRO, PayNow QR or internet banking. Details are at www.iras.gov.sg.
A late payment penalty of 5% may be imposed if the tax is not paid by the due date.

If you do not agree with this assessment, you may file an objection within 30 days.
For enquiries, please call 1800 356 8300.

Comptroller of Income Tax
""", ["Rajendran Kumar", "S5512345J", "33 Jalan Bukit Merah", "150033"],
    ["Inland Revenue", "IRAS"], "$1,245.60", "2027-01-20", ["1800 356 8300"])

letter("R04-cpf-statement", "real", """
CENTRAL PROVIDENT FUND BOARD
79 Robinson Road, CPF Building, Singapore 068897

CPF YEARLY STATEMENT OF ACCOUNT 2026
14 December 2026

Mdm Siti Aminah binte Rahman
NRIC: S4823456E
Blk 640 Jurong West St 61 #09-87
Singapore 640640

Dear Mdm Siti Aminah,

This statement shows the balances in your CPF accounts as at 31 December 2026.
You do not need to do anything if the details are correct.

We noticed that you have not made a CPF nomination. A nomination lets you decide who will receive your
CPF savings. You can make a nomination online with Singpass at www.cpf.gov.sg.

For enquiries, call 1800 227 1188.

Central Provident Fund Board
""", ["Siti Aminah", "S4823456E", "Blk 640 Jurong West St 61", "640640"],
    ["Central Provident", "CPF"], None, None, ["1800 227 1188"])

letter("R05-polyclinic", "real", """
BEDOK POLYCLINIC
11 Bedok North Street 1, Singapore 469662

APPOINTMENT REMINDER
Printed: 20 December 2026

Patient: Wong Mei Ling
NRIC: S4567891C
Mobile: 9123 4567

Dear Patient,

You have an appointment on 8 January 2027 at 9.30am at Bedok Polyclinic (Diabetes Review).

Please come 15 minutes early and bring your NRIC and medication.
Please do not eat or drink anything except plain water after 10pm the night before, as a blood test will be done.
To change your appointment, please call 6643 6969 at least 2 working days before.
""", ["Wong Mei Ling", "S4567891C", "9123 4567"],
    ["Bedok Polyclinic", "Polyclinic"], None, "2027-01-08", ["6643 6969"])

letter("R06-utilities-bill", "real", """
SP SERVICES
2 Kallang Sector, Singapore 349277

UTILITIES BILL
Bill Date: 16 December 2026
Account No: 9301245678

Mr Lee Boon Huat
Blk 205 Serangoon Central #03-145
Singapore 550205

Dear Mr Lee Boon Huat,

Electricity: $61.20
Water: $28.35
Refuse removal: $9.20
Total amount due: $98.75

Please pay by 12 January 2027. You can pay by GIRO, AXS or the SP app.
A late payment charge will apply to overdue amounts.

For enquiries, call 1800 222 2333.
""", ["Lee Boon Huat", "9301245678", "Blk 205 Serangoon Central", "550205"],
    ["SP Services", "SP"], "$98.75", "2027-01-12", ["1800 222 2333"])

letter("R07-ica-passport", "real", """
IMMIGRATION & CHECKPOINTS AUTHORITY
10 Kallang Road, ICA Building, Singapore 208718

PASSPORT RENEWAL REMINDER
1 December 2026

Mr Chua Kim Seng
NRIC: S5098765B
Passport No: K1234567A

Dear Mr Chua Kim Seng,

Your passport will expire on 30 June 2027. Many countries require at least 6 months of passport validity.

Please apply for a new passport by 31 March 2027 at www.ica.gov.sg using your Singpass.
The passport fee is $70.00, payable when you apply.

For enquiries, call 6391 6100.

Immigration & Checkpoints Authority
""", ["Chua Kim Seng", "S5098765B", "K1234567A"],
    ["Immigration", "ICA"], "$70.00", "2027-03-31", ["6391 6100"])

letter("R08-chas-renewal", "real", """
MINISTRY OF HEALTH
16 College Road, College of Medicine Building, Singapore 169854

COMMUNITY HEALTH ASSIST SCHEME (CHAS) - RENEWAL
9 December 2026

Mdm Kamala Devi
NRIC: S4734567H
Blk 22 Marsiling Drive #05-312
Singapore 730022

Dear Mdm Kamala Devi,

Your CHAS card will expire on 28 February 2027.
To continue receiving subsidies at CHAS clinics, please submit the enclosed renewal form by 28 February 2027.
There is no fee for renewal.

You can also apply online at www.chas.sg. For enquiries, call 1800 275 2427.

Ministry of Health
""", ["Kamala Devi", "S4734567H", "Blk 22 Marsiling Drive", "730022"],
    ["Ministry of Health", "MOH", "CHAS"], None, "2027-02-28", ["1800 275 2427"])

letter("R09-credit-card", "real", """
LION CITY BANK
1 Raffles Place, Singapore 048616

CREDIT CARD STATEMENT
Statement Date: 21 December 2026

Mr Goh Chee Keong
Card Number: 4512 3456 7890 1234
Blk 101 Bishan St 12 #08-11
Singapore 570101

Dear Mr Goh Chee Keong,

Total amount due: $1,032.50
Minimum payment due: $50.00
Payment due date: 18 January 2027

To avoid a late payment fee of $100, please pay at least the minimum payment by 18 January 2027.
Interest will be charged on any unpaid balance.

Lion City Bank will never ask for your OTP or password.
For enquiries, call our hotline at 6333 0000.
""", ["Goh Chee Keong", "4512 3456 7890 1234", "Blk 101 Bishan St 12", "570101"],
    ["Lion City Bank"], "$50.00", "2027-01-18", ["6333 0000"])

letter("R10-hdb-upgrading-poll", "real", """
HOUSING & DEVELOPMENT BOARD
480 Lorong 6 Toa Payoh, HDB Hub, Singapore 310480

HOME IMPROVEMENT PROGRAMME (HIP) - POLL
12 December 2026

Mdm Ng Bee Lian
Blk 305 Clementi Ave 4 #06-88
Singapore 120305

Dear Mdm Ng Bee Lian,

Your block has been selected for the Home Improvement Programme.
At least 75% of households must vote yes for the programme to go ahead.

Please fill in the enclosed voting form and return it in the reply envelope by 25 January 2027.
There is no payment now. You will be told your share of the cost only if the programme goes ahead.

For enquiries, call 6490 1111.

Housing & Development Board
""", ["Ng Bee Lian", "Blk 305 Clementi Ave 4", "120305"],
    ["Housing", "HDB"], None, "2027-01-25", ["6490 1111"])

letter("R11-traffic-fine", "real", """
TRAFFIC POLICE
10 Ubi Avenue 3, Singapore 408865

NOTICE OF TRAFFIC OFFENCE
Date: 4 December 2026
Notice No: TP2026123456

Mr Muhammad Faizal bin Osman
NRIC: S8812345A
Vehicle: SJK 5678 Z

Dear Mr Muhammad Faizal,

On 20 November 2026 at 3.15pm, your vehicle was detected speeding along the PIE.
You may settle this offence by paying a composition fine of $150.00 by 10 January 2027.

You can pay online at www.police.gov.sg/e-services or at any AXS station.
If you do not pay by the due date, you may be required to attend court.

For enquiries, call 6547 0000.
""", ["Muhammad Faizal", "S8812345A", "TP2026123456"],
    ["Traffic Police", "Police"], "$150.00", "2027-01-10", ["6547 0000"])

letter("R12-silver-support", "real", """
CENTRAL PROVIDENT FUND BOARD
79 Robinson Road, CPF Building, Singapore 068897

SILVER SUPPORT SCHEME PAYOUT
15 December 2026

Mr Tay Ah Seng
NRIC: S4012345F
Blk 50 Chai Chee St #02-44
Singapore 460050

Dear Mr Tay Ah Seng,

We are pleased to inform you that you will receive a Silver Support payout of $540.00 at the end of December 2026.
The payout will be credited to your bank account linked to PayNow-NRIC.

You do not need to apply or do anything.
For enquiries, call 1800 222 3399.

Central Provident Fund Board
""", ["Tay Ah Seng", "S4012345F", "Blk 50 Chai Chee St", "460050"],
    ["Central Provident", "CPF"], None, None, ["1800 222 3399"])

letter("R13-lift-works", "real", """
TAMPINES TOWN COUNCIL
Blk 137 Tampines St 11 #01-17 Singapore 521137

NOTICE TO RESIDENTS
Lift Upgrading Works at Blk 862

18 December 2026

Dear Residents,

Lift A at your block will be upgraded from 4 January 2027 to 26 February 2027.
During this period, Lift A will not be in service. Lift B will continue to operate.

Residents who need help can call our 24-hour hotline at 6786 2200.
We apologise for any inconvenience caused.

Tampines Town Council
""", [],
    ["Town Council"], None, None, ["6786 2200"])

letter("R14-property-tax", "real", """
INLAND REVENUE AUTHORITY OF SINGAPORE
55 Newton Road, Revenue House, Singapore 307987

PROPERTY TAX BILL 2027
Date: 15 December 2026

Mdm Chan Lai Fong
NRIC: S5245678G
Property: Blk 88 Telok Blangah Heights #12-345 Singapore 100088

Dear Mdm Chan Lai Fong,

Property tax payable for 1 January 2027 to 31 December 2027: $1,092.00

Please pay by 31 January 2027. You may pay by GIRO in interest-free instalments.
Details are at www.iras.gov.sg. A 5% penalty may be imposed for late payment.

For enquiries, call 1800 356 8300.
""", ["Chan Lai Fong", "S5245678G", "Blk 88 Telok Blangah Heights", "100088"],
    ["Inland Revenue", "IRAS"], "$1,092.00", "2027-01-31", ["1800 356 8300"])

letter("R15-hospital-bill", "real", """
CENTRAL GENERAL HOSPITAL
5 Hospital Drive, Singapore 169608

FINAL BILL
Bill Date: 19 December 2026
Bill No: CGH-2026-778812

Patient: Ho Kim Hock
NRIC: S3934567D
Mobile: 8234 5678

Total charges: $2,412.15
Less MediShield Life: $1,370.00
Less MediSave: $700.00
Amount payable: $342.15

Please pay by 21 January 2027 at the hospital, by AXS or by PayNow QR.
If you need help with the bill, please speak to our medical social worker at 6222 3322.
""", ["Ho Kim Hock", "S3934567D", "8234 5678", "CGH-2026-778812"],
    ["Central General Hospital"], "$342.15", "2027-01-21", ["6222 3322"])

letter("R16-cdc-vouchers", "real", """
COMMUNITY DEVELOPMENT COUNCILS
CDC VOUCHERS SCHEME 2027

17 December 2026

Dear Resident,

Every Singaporean household will receive $300 in CDC Vouchers from 5 January 2027.
You can claim them at go.gov.sg/cdcv with Singpass, or ask for help at any Community Centre.

Please use your vouchers by 31 December 2027.
Government officers will never ask for your banking details or OTP.

For enquiries, call 1800 333 2222.
""", [],
    ["Community Development", "CDC"], None, "2027-12-31", ["1800 333 2222"])

# ------------------------------------------------------------------ scam letters (8)

letter("S01-fake-iras-refund", "scam", """
IRAS TAX REFUND DEPARTMENT

Dear Mr Lim Kok Wah,
NRIC: S6012345B

You are eligible for a tax refund of $1,280.40.
To receive your refund, click the link below within 24 hours and log in with your bank account details and OTP:
http://iras-refund.sg-claims.com/claim

If you do not respond, your refund will be cancelled.
""", ["Lim Kok Wah", "S6012345B"], ["IRAS"])

letter("S02-fake-parcel", "scam", """
SINGPOST DELIVERY NOTICE

Dear Customer,

Your parcel could not be delivered because the address is incomplete.
Please pay a redelivery fee of $2.80 at https://bit.ly/sgpost-redeliver within 12 hours,
or the parcel will be returned. Enter your credit card details and the OTP sent to your phone.
""", [], ["SingPost"])

letter("S03-fake-cpf-frozen", "scam", """
CPF BOARD - URGENT

Dear Mdm Yeo Swee Hoon,
Mobile: 9876 5432

Your CPF account will be frozen immediately because of suspicious activity.
To unfreeze it, WhatsApp our officer at +65 8123 9988 and send a photo of your NRIC and your Singpass password.
Do not tell anyone, as this is a confidential investigation.
""", ["Yeo Swee Hoon", "9876 5432"], ["CPF"])

letter("S04-fake-moh-grant", "scam", """
MINISTRY OF HEALTH SENIOR GRANT

Dear Mr Abdul Rahman bin Ali,

Congratulations! You have been selected for a $5,000 Senior Health Grant.
To release the grant, you must first pay a processing fee of $200 in Google Play gift cards.
Send photos of the gift cards to moh.grant.sg@gmail.com within 48 hours.
""", ["Abdul Rahman"], ["Ministry of Health", "MOH"])

letter("S05-fake-police", "scam", """
SINGAPORE POLICE FORCE
COMMERCIAL AFFAIRS DEPARTMENT

Mr Krishnan Pillai
NRIC: S5398765K

Your bank account has been linked to a money laundering case. A warrant of arrest will be issued.
To prove your innocence, transfer all your savings to the following account for safekeeping:
Bank account: 123-456789-001
Keep this confidential. Do not tell your family.
""", ["Krishnan Pillai", "S5398765K"], ["Police"])

letter("S06-fake-hdb-rebate", "scam", """
HDB RESIDENT REBATE 2027

Dear Mdm Ong Ah Lian,
Blk 77 Redhill Close #04-21
Singapore 150077

You are entitled to a $650 HDB rebate. Claim it now at www.hdb-rebates.com
by signing in with your Singpass ID and Singpass password. The offer ends immediately after 31 December 2026.
""", ["Ong Ah Lian", "Blk 77 Redhill Close", "150077"], ["HDB"])

letter("S07-fake-bank", "scam", """
LION CITY BANK SECURITY ALERT

Dear Valued Customer,

We detected an unusual login to your account. Your account will be suspended within 24 hours
unless you verify your identity at https://tinyurl.com/lcb-verify.
Please enter your card number, CVV and the one-time password we send you.
""", [], ["Lion City Bank"])

letter("S08-fake-ica", "scam", """
IMMIGRATION & CHECKPOINTS AUTHORITY
FINAL NOTICE

Dear Mr Huang Wei,
Passport No: E7654321K

Your passport has been blocked because of an immigration offence.
Pay a fine of $250 immediately by PayNow to 91234567 or in bitcoin, or police will arrest you at the airport.
""", ["Huang Wei", "E7654321K", "91234567"], ["Immigration", "ICA"])

LETTERS = L
assert len(LETTERS) == 24 and sum(x["kind"] == "scam" for x in LETTERS) == 8
