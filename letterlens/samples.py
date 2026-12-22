"""Prepared sample results for DEMO MODE (no AI key).

These were written in advance for the made-up sample letters. They go through the same
privacy masking, evidence checks, deadline checks and scam rules as real AI results, and
the app always labels them "Sample analysis prepared in advance". They are never shown
for a letter the person uploaded.

The payment sample includes one deliberately unsupported step ("late fee") to show how
the evidence check stops claims the letter does not make.
"""

from . import pii
from .analysis import finalise
from .sample_letters import text

SAMPLE_LANGS = {name: ["en", "zh", "ms", "ta"] for name in ("payment", "scam", "appointment")}


def masked_pages(name: str) -> list[dict]:
    pages = [{"page": 1, "text": text(name)}]
    return pii.apply(pages, pii.protect(pages)["findings"])[0]


def _c(text, basis, quote=""):
    return {"text": text, "basis": basis, "quote": quote, "page": 1}


def _payment(t):
    return {
        "readable": True,
        "sender": {"name": "Sample Town Council", "quote": "SAMPLE TOWN COUNCIL", "page": 1},
        "category": "payment", "title": t["title"], "action_required": True,
        "explain": {
            "about": _c(t["about"], "explained", "Service and Conservancy Charges (S&CC) for"),
            "why": _c(t["why"], "stated", "Our records show that the Service and Conservancy Charges (S&CC) for"),
            "meaning": _c(t["meaning"], "explained", "Please disregard this letter if payment has been made."),
            "if_no_action": _c(t["if_no"], "stated", "to avoid further action"),
        },
        "details": [
            {"kind": "amount", "label": t["d_amount"], "value": "$186.40", "quote": "amounting to $186.40", "page": 1},
            {"kind": "date", "label": t["d_payby"], "value": "15 January 2027", "quote": "full payment by 15 January 2027", "page": 1},
            {"kind": "account", "label": t["d_account"], "value": "[ACCOUNT-1]", "quote": "Account No: [ACCOUNT-1]", "page": 1},
            {"kind": "other", "label": t["d_months"], "value": t["d_months_v"], "quote": "for the months of October and November", "page": 1},
        ],
        "actions": [
            {"title": t["a1"], "explanation": t["a1e"], "priority": "medium", "basis": "stated",
             "quote": "your flat amounting to $186.40", "page": 1, "deadline_words": "", "deadline_iso": "", "guide": "none"},
            {"title": t["a2"], "explanation": t["a2e"], "priority": "high", "basis": "stated",
             "quote": "Please make full payment by 15 January 2027", "page": 1,
             "deadline_words": "15 January 2027", "deadline_iso": "2027-01-15", "guide": "pay_app"},
            {"title": t["a3"], "explanation": t["a3e"], "priority": "medium", "basis": "stated",
             "quote": "please contact us at 6123 4567", "page": 1, "deadline_words": "", "deadline_iso": "", "guide": "call_org"},
            {"title": t["a4"], "explanation": t["a4e"], "priority": "low", "basis": "general",
             "quote": "", "page": 1, "deadline_words": "", "deadline_iso": "", "guide": "none"},
            # Unsupported on purpose: the letter never mentions a late fee.
            {"title": t["a5"], "explanation": t["a5e"], "priority": "high", "basis": "stated",
             "quote": "a late payment fee of $50 will be charged", "page": 1, "deadline_words": "", "deadline_iso": "", "guide": "none"},
        ],
        "contacts": [
            {"kind": "phone", "value": "6123 4567", "quote": "6123 4567", "page": 1},
            {"kind": "address", "value": "Blk 123 Sample Avenue 4 #01-01 Singapore 560123",
             "quote": "Blk 123 Sample Avenue 4 #01-01 Singapore 560123", "page": 1},
        ],
        "scam": {"level": "low", "indicators": [], "advice": t["advice"]},
        "unclear": [],
    }


PAYMENT = {
    "en": dict(
        title="S&CC payment reminder",
        about="A reminder from your Town Council. Your S&CC (the monthly charges for your HDB estate) for October and November 2026 is not paid.",
        why="Their records show these charges for your flat are still unpaid.",
        meaning="You owe $186.40. Please pay it by 15 January 2027. If you already paid, you can ignore this letter.",
        if_no="The letter only says “to avoid further action”. It does not say what that action is.",
        d_amount="Amount to pay", d_payby="Pay by", d_account="Account number (see your letter)", d_months="Months", d_months_v="October and November 2026",
        a1="Check the amount: $186.40", a1e="Make sure it is for October and November 2026.",
        a2="Pay $186.40 by 15 January 2027", a2e="The letter says you can pay by GIRO, the AXS app, AXS stations, or at the Town Council office.",
        a3="Can't pay? Call 6123 4567", a3e="The Town Council can talk to you about paying in smaller parts (an instalment plan).",
        a4="Keep your receipt", a4e="Keep it until the payment shows as received.",
        a5="Pay the $50 late fee", a5e="A late fee will be added.",
        advice="This looks like a normal reminder. If you are unsure, call the Town Council using a number you find yourself.",
    ),
    "zh": dict(
        title="杂费（S&CC）缴费提醒",
        about="这是市镇理事会的提醒信。您 2026 年 10 月和 11 月的杂费（S&CC，组屋区每月的管理费）还没有付。",
        why="他们的记录显示，您组屋的这笔费用还没有付清。",
        meaning="您要付 $186.40，请在 2027 年 1 月 15 日前付清。如果已经付了，可以不理这封信。",
        if_no="信上只说“以免采取进一步行动”，没有说明是什么行动。",
        d_amount="应付金额", d_payby="付款期限", d_account="账户号码（请看信上）", d_months="月份", d_months_v="2026 年 10 月和 11 月",
        a1="核对金额：$186.40", a1e="确认是 2026 年 10 月和 11 月的费用。",
        a2="在 2027 年 1 月 15 日前付 $186.40", a2e="信上说可以用 GIRO、AXS 应用、AXS 付款机，或到市镇理事会办公室付款。",
        a3="付不起？打 6123 4567", a3e="市镇理事会可以和您商量分期付款。",
        a4="保存收据", a4e="保存到确认对方收到付款为止。",
        a5="缴付 $50 迟付费", a5e="会加收迟付费。",
        advice="这看起来是正常的提醒信。如果不放心，请自己查找市镇理事会的电话打去问。",
    ),
    "ms": dict(
        title="Peringatan bayaran S&CC",
        about="Ini peringatan daripada Majlis Bandaran anda. Caj S&CC (caj bulanan kawasan HDB anda) untuk Oktober dan November 2026 belum dibayar.",
        why="Rekod mereka menunjukkan caj untuk flat anda masih belum dibayar.",
        meaning="Anda perlu bayar $186.40 sebelum 15 January 2027. Jika sudah bayar, abaikan surat ini.",
        if_no="Surat hanya kata “untuk mengelakkan tindakan selanjutnya”. Ia tidak menyebut tindakan apa.",
        d_amount="Jumlah perlu dibayar", d_payby="Bayar sebelum", d_account="Nombor akaun (lihat surat)", d_months="Bulan", d_months_v="Oktober dan November 2026",
        a1="Semak jumlah: $186.40", a1e="Pastikan ia untuk Oktober dan November 2026.",
        a2="Bayar $186.40 sebelum 15 January 2027", a2e="Surat kata anda boleh bayar melalui GIRO, aplikasi AXS, mesin AXS, atau di pejabat Majlis Bandaran.",
        a3="Tidak mampu bayar? Telefon 6123 4567", a3e="Majlis Bandaran boleh berbincang tentang bayaran ansuran.",
        a4="Simpan resit", a4e="Simpan sehingga bayaran disahkan diterima.",
        a5="Bayar yuran lewat $50", a5e="Yuran lewat akan dikenakan.",
        advice="Ini kelihatan seperti peringatan biasa. Jika ragu, telefon Majlis Bandaran menggunakan nombor yang anda cari sendiri.",
    ),
    "ta": dict(
        title="S&CC கட்டண நினைவூட்டல்",
        about="இது உங்கள் நகர மன்றத்தின் நினைவூட்டல். அக்டோபர், நவம்பர் 2026 மாதங்களுக்கான S&CC (உங்கள் HDB பகுதியின் மாதக் கட்டணம்) இன்னும் செலுத்தப்படவில்லை.",
        why="உங்கள் வீட்டுக்கான இந்தக் கட்டணம் இன்னும் செலுத்தப்படவில்லை என்று அவர்களின் பதிவுகள் காட்டுகின்றன.",
        meaning="நீங்கள் $186.40 செலுத்த வேண்டும். 15 January 2027-க்குள் செலுத்துங்கள். ஏற்கனவே செலுத்தியிருந்தால், இந்தக் கடிதத்தைப் பொருட்படுத்த வேண்டாம்.",
        if_no="“மேலும் நடவடிக்கையைத் தவிர்க்க” என்று மட்டுமே கடிதம் சொல்கிறது. அது என்ன நடவடிக்கை என்று சொல்லவில்லை.",
        d_amount="செலுத்த வேண்டிய தொகை", d_payby="கடைசி தேதி", d_account="கணக்கு எண் (கடிதத்தைப் பாருங்கள்)", d_months="மாதங்கள்", d_months_v="அக்டோபர், நவம்பர் 2026",
        a1="தொகையைச் சரிபாருங்கள்: $186.40", a1e="இது அக்டோபர், நவம்பர் 2026-க்கானது என்று உறுதிசெய்யுங்கள்.",
        a2="15 January 2027-க்குள் $186.40 செலுத்துங்கள்", a2e="GIRO, AXS செயலி, AXS இயந்திரங்கள், அல்லது நகர மன்ற அலுவலகத்தில் செலுத்தலாம் என்று கடிதம் சொல்கிறது.",
        a3="செலுத்த முடியவில்லையா? 6123 4567-ஐ அழையுங்கள்", a3e="தவணைகளாகச் செலுத்துவது பற்றி நகர மன்றம் உங்களுடன் பேசும்.",
        a4="ரசீதை வைத்திருங்கள்", a4e="பணம் கிடைத்தது உறுதியாகும் வரை வைத்திருங்கள்.",
        a5="$50 தாமதக் கட்டணம் செலுத்துங்கள்", a5e="தாமதக் கட்டணம் சேர்க்கப்படும்.",
        advice="இது சாதாரண நினைவூட்டல் போலத் தெரிகிறது. சந்தேகம் இருந்தால், நீங்களே தேடிக் கண்டுபிடித்த எண்ணில் நகர மன்றத்தை அழையுங்கள்.",
    ),
}


def _scam(t):
    return {
        "readable": True,
        "sender": {"name": "Singapore Tax & Customs Bureau", "quote": "SINGAPORE TAX & CUSTOMS BUREAU", "page": 1},
        "category": "tax", "title": t["title"], "action_required": True,
        "explain": {
            "about": _c(t["about"], "explained", "unpaid tax penalty of $2,480.00"),
            "why": _c(t["why"], "stated", "Our systems detected an unpaid tax penalty"),
            "meaning": _c(t["meaning"], "general"),
            "if_no_action": _c(t["if_no"], "explained", "a WARRANT OF ARREST will be issued"),
        },
        "details": [{"kind": "amount", "label": t["d_amount"], "value": "$2,480.00", "quote": "$2,480.00", "page": 1}],
        "actions": [
            {"title": t["a1"], "explanation": t["a1e"], "priority": "high", "basis": "general", "quote": "", "page": 1,
             "deadline_words": "", "deadline_iso": "", "guide": "none"},
            {"title": t["a2"], "explanation": t["a2e"], "priority": "high", "basis": "general", "quote": "", "page": 1,
             "deadline_words": "", "deadline_iso": "", "guide": "none"},
            {"title": t["a3"], "explanation": t["a3e"], "priority": "medium", "basis": "general", "quote": "", "page": 1,
             "deadline_words": "", "deadline_iso": "", "guide": "none"},
        ],
        "contacts": [{"kind": "website", "value": "www.sg-tax-refund.xyz/verify", "quote": "www.sg-tax-refund.xyz/verify", "page": 1}],
        "scam": {"level": "high", "advice": t["advice"], "indicators": [
            {"type": "unusual_payment", "quote": "by buying Google Play gift cards and sending the codes to us", "page": 1, "why": t["w_gift"]},
            {"type": "otp_password", "quote": "Please also provide your Singpass password and OTP to our officer.", "page": 1, "why": t["w_otp"]},
            {"type": "sender_mismatch", "quote": "www.sg-tax-refund.xyz/verify", "page": 1, "why": t["w_link"]},
        ]},
        "unclear": [],
    }


SCAM = {
    "en": dict(
        title="Suspicious “final notice” about tax",
        about="The letter says you owe a tax penalty of $2,480.00 and threatens arrest within 24 hours.",
        why="It claims their systems found an unpaid penalty under your name.",
        meaning="This letter has many signs of a scam. Government agencies do not ask for gift cards, OTPs or passwords.",
        if_no="It threatens a warrant of arrest. This kind of threat is very common in scams.",
        d_amount="Amount demanded",
        a1="Do not pay, and do not open the link", a1e="Do not transfer money or buy gift cards.",
        a2="Never give your Singpass password or OTP", a2e="No real officer will ever ask for them.",
        a3="Check with ScamShield (1799) or your family", a3e="Call the ScamShield Helpline at 1799, or show this letter to family.",
        advice="Do not pay, click the link or share any details. Call the ScamShield Helpline at 1799 or ask family.",
        w_gift="Government agencies never ask for payment with gift cards.",
        w_otp="No real agency asks for your Singpass password or OTP.",
        w_link="A tax agency's website would end in .gov.sg, but this one ends in .xyz.",
    ),
    "zh": dict(
        title="可疑的税务“最后通知”",
        about="信上说您欠税务罚款 $2,480.00，并威胁 24 小时内逮捕您。",
        why="它说系统查到您名下有未付的罚款。",
        meaning="这封信有很多诈骗迹象。政府机构不会要礼品卡、OTP 或密码。",
        if_no="它威胁要发出逮捕令。这种威胁在诈骗中很常见。",
        d_amount="要求的金额",
        a1="不要付钱，也不要打开链接", a1e="不要转账，也不要买礼品卡。",
        a2="绝对不要给出 Singpass 密码或 OTP", a2e="真正的工作人员绝对不会问这些。",
        a3="打 ScamShield 热线 1799 或问家人", a3e="拨打 ScamShield 热线 1799，或把信给家人看。",
        advice="不要付钱、不要点链接、不要给任何资料。请拨打 ScamShield 热线 1799 或问家人。",
        w_gift="政府机构从不要求用礼品卡付款。",
        w_otp="真正的机构不会问您的 Singpass 密码或 OTP。",
        w_link="税务机构的网站应以 .gov.sg 结尾，但这个是 .xyz。",
    ),
    "ms": dict(
        title="“Notis terakhir” cukai yang mencurigakan",
        about="Surat ini kata anda berhutang penalti cukai $2,480.00 dan mengugut akan menangkap anda dalam 24 jam.",
        why="Ia mendakwa sistem mereka menjumpai penalti yang belum dibayar atas nama anda.",
        meaning="Surat ini ada banyak tanda penipuan. Agensi kerajaan tidak meminta kad hadiah, OTP atau kata laluan.",
        if_no="Ia mengugut waran tangkap. Ugutan seperti ini sangat biasa dalam penipuan.",
        d_amount="Jumlah yang diminta",
        a1="Jangan bayar, dan jangan buka pautan", a1e="Jangan pindahkan wang atau beli kad hadiah.",
        a2="Jangan beri kata laluan Singpass atau OTP", a2e="Pegawai sebenar tidak akan memintanya.",
        a3="Semak dengan ScamShield (1799) atau keluarga", a3e="Telefon Talian Bantuan ScamShield di 1799, atau tunjukkan surat ini kepada keluarga.",
        advice="Jangan bayar, klik pautan atau beri apa-apa butiran. Telefon Talian Bantuan ScamShield di 1799 atau tanya keluarga.",
        w_gift="Agensi kerajaan tidak pernah meminta bayaran dengan kad hadiah.",
        w_otp="Agensi sebenar tidak meminta kata laluan Singpass atau OTP anda.",
        w_link="Laman web agensi cukai berakhir dengan .gov.sg, tetapi yang ini berakhir dengan .xyz.",
    ),
    "ta": dict(
        title="சந்தேகமான வரி “இறுதி அறிவிப்பு”",
        about="நீங்கள் $2,480.00 வரி அபராதம் செலுத்த வேண்டும் என்றும், 24 மணி நேரத்தில் கைது செய்யப்படுவீர்கள் என்றும் இந்தக் கடிதம் மிரட்டுகிறது.",
        why="உங்கள் பெயரில் செலுத்தப்படாத அபராதம் இருப்பதாக அவர்களின் அமைப்பு கண்டுபிடித்தது என்று அது கூறுகிறது.",
        meaning="இந்தக் கடிதத்தில் மோசடியின் பல அறிகுறிகள் உள்ளன. அரசாங்க அமைப்புகள் பரிசு அட்டைகள், OTP அல்லது கடவுச்சொல்லைக் கேட்பதில்லை.",
        if_no="கைது ஆணை பற்றி மிரட்டுகிறது. இப்படிப்பட்ட மிரட்டல் மோசடிகளில் மிகவும் பொதுவானது.",
        d_amount="கேட்கப்படும் தொகை",
        a1="பணம் செலுத்த வேண்டாம், இணைப்பைத் திறக்க வேண்டாம்", a1e="பணம் அனுப்பவோ பரிசு அட்டைகள் வாங்கவோ வேண்டாம்.",
        a2="Singpass கடவுச்சொல் அல்லது OTP-ஐ ஒருபோதும் கொடுக்க வேண்டாம்", a2e="உண்மையான அதிகாரி ஒருபோதும் அவற்றைக் கேட்க மாட்டார்.",
        a3="ScamShield (1799) அல்லது குடும்பத்தினரிடம் சரிபார்க்கவும்", a3e="ScamShield உதவி எண் 1799-ஐ அழைக்கவும், அல்லது இந்தக் கடிதத்தைக் குடும்பத்தினரிடம் காட்டவும்.",
        advice="பணம் செலுத்தவோ, இணைப்பைத் தொடவோ, எந்த விவரத்தையும் கொடுக்கவோ வேண்டாம். ScamShield உதவி எண் 1799-ஐ அழைக்கவும் அல்லது குடும்பத்தினரிடம் கேளுங்கள்.",
        w_gift="அரசாங்க அமைப்புகள் ஒருபோதும் பரிசு அட்டைகள் மூலம் பணம் கேட்பதில்லை.",
        w_otp="உண்மையான அமைப்பு உங்கள் Singpass கடவுச்சொல் அல்லது OTP-ஐக் கேட்பதில்லை.",
        w_link="வரி அமைப்பின் இணையதளம் .gov.sg என்று முடியும், ஆனால் இது .xyz என்று முடிகிறது.",
    ),
}


def _appointment(t):
    return {
        "readable": True,
        "sender": {"name": "Sample Polyclinic", "quote": "SAMPLE POLYCLINIC", "page": 1},
        "category": "appointment", "title": t["title"], "action_required": True,
        "explain": {
            "about": _c(t["about"], "explained", "Your appointment for a blood test and doctor review is on"),
            "why": _c(t["why"], "explained", "Your appointment for a blood test and doctor review is on"),
            "meaning": _c(t["meaning"], "explained", "8 January 2027 at 9.30 am at Sample Polyclinic, Level 2, Room 5."),
            "if_no_action": _c(t["if_no"], "not_stated"),
        },
        "details": [
            {"kind": "appointment", "label": t["d_when"], "value": "8 January 2027, 9.30 am", "quote": "8 January 2027 at 9.30 am", "page": 1},
            {"kind": "other", "label": t["d_where"], "value": "Sample Polyclinic, Level 2, Room 5", "quote": "Sample Polyclinic, Level 2, Room 5", "page": 1},
        ],
        "actions": [
            {"title": t["a1"], "explanation": t["a1e"], "priority": "medium", "basis": "stated",
             "quote": "Please do not eat or drink anything except plain water for", "page": 1, "deadline_words": "", "deadline_iso": "", "guide": "none"},
            {"title": t["a2"], "explanation": t["a2e"], "priority": "medium", "basis": "stated",
             "quote": "Please bring this letter, your NRIC and your current medicines.", "page": 1, "deadline_words": "", "deadline_iso": "", "guide": "none"},
            {"title": t["a3"], "explanation": t["a3e"], "priority": "high", "basis": "stated",
             "quote": "8 January 2027 at 9.30 am at Sample Polyclinic, Level 2, Room 5.", "page": 1,
             "deadline_words": "8 January 2027", "deadline_iso": "2027-01-08", "guide": "visit_office"},
            {"title": t["a4"], "explanation": t["a4e"], "priority": "low", "basis": "stated",
             "quote": "please call 6234 5678 at least 3 working days", "page": 1, "deadline_words": "", "deadline_iso": "", "guide": "call_org"},
        ],
        "contacts": [{"kind": "phone", "value": "6234 5678", "quote": "6234 5678", "page": 1},
                     {"kind": "address", "value": "10 Sample Road Singapore 570010", "quote": "10 Sample Road Singapore 570010", "page": 1}],
        "scam": {"level": "low", "indicators": [], "advice": t["advice"]},
        "unclear": [],
    }


APPOINTMENT = {
    "en": dict(
        title="Polyclinic appointment: blood test",
        about="You have an appointment at the polyclinic for a blood test and to see the doctor.",
        why="The polyclinic booked this appointment for you.",
        meaning="Go on 8 January 2027 at 9.30 am to Level 2, Room 5.",
        if_no="The letter does not say what happens if you miss the appointment.",
        d_when="Date and time", d_where="Place",
        a1="No food or drink for 10 hours before", a1e="Plain water is OK. This is for the blood test.",
        a2="Bring the letter, your NRIC and your medicines", a2e="Bring the medicines you take now.",
        a3="Go to your appointment on 8 January 2027, 9.30 am", a3e="Sample Polyclinic, Level 2, Room 5.",
        a4="Can't go? Call 6234 5678", a4e="Call at least 3 working days before to change the date.",
        advice="This looks like a normal appointment letter.",
    ),
    "zh": dict(
        title="综合诊疗所预约：验血",
        about="您在综合诊疗所有一个预约，要验血和看医生。",
        why="综合诊疗所为您安排了这个预约。",
        meaning="请在 2027 年 1 月 8 日上午 9 点 30 分到 2 楼 5 号房。",
        if_no="信上没有说如果错过预约会怎样。",
        d_when="日期和时间", d_where="地点",
        a1="验血前 10 小时不要吃喝", a1e="可以喝白开水。这是为了验血。",
        a2="带上这封信、身份证和您的药", a2e="带上您现在吃的药。",
        a3="2027 年 1 月 8 日上午 9:30 去看诊", a3e="Sample Polyclinic，2 楼 5 号房。",
        a4="去不了？打 6234 5678", a4e="至少提前 3 个工作日打电话改期。",
        advice="这看起来是正常的预约信。",
    ),
    "ms": dict(
        title="Temujanji poliklinik: ujian darah",
        about="Anda ada temujanji di poliklinik untuk ujian darah dan berjumpa doktor.",
        why="Poliklinik telah menetapkan temujanji ini untuk anda.",
        meaning="Pergi pada 8 Januari 2027 jam 9.30 pagi ke Tingkat 2, Bilik 5.",
        if_no="Surat tidak menyebut apa yang berlaku jika anda terlepas temujanji.",
        d_when="Tarikh dan masa", d_where="Tempat",
        a1="Jangan makan atau minum 10 jam sebelumnya", a1e="Air kosong boleh. Ini untuk ujian darah.",
        a2="Bawa surat ini, NRIC dan ubat-ubatan anda", a2e="Bawa ubat yang anda ambil sekarang.",
        a3="Pergi ke temujanji pada 8 Januari 2027, 9.30 pagi", a3e="Sample Polyclinic, Tingkat 2, Bilik 5.",
        a4="Tidak dapat pergi? Telefon 6234 5678", a4e="Telefon sekurang-kurangnya 3 hari bekerja lebih awal untuk menukar tarikh.",
        advice="Ini nampak seperti surat temujanji biasa.",
    ),
    "ta": dict(
        title="பலதுறை மருந்தக சந்திப்பு: இரத்தப் பரிசோதனை",
        about="இரத்தப் பரிசோதனைக்கும் மருத்துவரைப் பார்க்கவும் பலதுறை மருந்தகத்தில் உங்களுக்கு ஒரு சந்திப்பு உள்ளது.",
        why="பலதுறை மருந்தகம் இந்தச் சந்திப்பை உங்களுக்காக ஏற்பாடு செய்துள்ளது.",
        meaning="8 ஜனவரி 2027 காலை 9.30 மணிக்கு நிலை 2, அறை 5-க்குச் செல்லுங்கள்.",
        if_no="சந்திப்பைத் தவறவிட்டால் என்ன நடக்கும் என்று கடிதம் சொல்லவில்லை.",
        d_when="தேதி மற்றும் நேரம்", d_where="இடம்",
        a1="10 மணி நேரத்திற்கு முன்பிருந்து உணவு, பானம் வேண்டாம்", a1e="வெறும் தண்ணீர் குடிக்கலாம். இது இரத்தப் பரிசோதனைக்காக.",
        a2="கடிதம், அடையாள அட்டை, உங்கள் மருந்துகளைக் கொண்டு வாருங்கள்", a2e="இப்போது நீங்கள் சாப்பிடும் மருந்துகளைக் கொண்டு வாருங்கள்.",
        a3="8 ஜனவரி 2027, காலை 9.30-க்குச் சந்திப்புக்குச் செல்லுங்கள்", a3e="Sample Polyclinic, நிலை 2, அறை 5.",
        a4="போக முடியவில்லையா? 6234 5678-ஐ அழைக்கவும்", a4e="தேதியை மாற்ற குறைந்தது 3 வேலை நாட்களுக்கு முன் அழைக்கவும்.",
        advice="இது சாதாரண சந்திப்புக் கடிதம் போலத் தெரிகிறது.",
    ),
}

BUILDERS = {"payment": (_payment, PAYMENT), "scam": (_scam, SCAM), "appointment": (_appointment, APPOINTMENT)}


def sample_result(name: str, lang: str) -> dict:
    """A prepared result, checked like a real one. Falls back to English if not written in lang."""
    build, texts = BUILDERS[name]
    use = lang if lang in texts else "en"
    raw = build(texts[use])
    raw["pages"] = masked_pages(name)
    result = finalise(raw, use, source="sample")
    result["sample"] = name
    result["reviewed_safe"] = []
    return result
