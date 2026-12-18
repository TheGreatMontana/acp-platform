"""
UACP — University Anti-Corruption Platform (BuxDU)
BuxDU rektorining 07.12.2026-yildagi 885-U-sonli buyrug'i (Nizom 3.2-bandi: <=10 slayd
hamda 2-ilova: 4x25 = 100 ballik Baholash mezonlari) asosida yangilangan 10 slaydli taqdimot.
Dizayn uslubi: Bukhara Academic Modernism / Swiss Civic Editorial (veb-platforma bilan uyg'un).
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

# Bukhara Academic Modernism Palette (Matches Redesigned Web UI)
COBALT = RGBColor(8, 26, 51)          # #081A33 — Deep Prussian Cobalt
COBALT_MID = RGBColor(16, 42, 76)     # #102A4C — Secondary Cobalt surface
MALACHITE = RGBColor(11, 122, 117)    # #0B7A75 — Bukhara Glazed Turquoise-Teal
TEAL_LIGHT = RGBColor(124, 226, 220)  # #7CE2DC — Soft Mint Accent on Dark
TEAL_SOFT = RGBColor(238, 248, 247)   # #EEF8F7
OCHRE = RGBColor(198, 134, 46)        # #C6862E — Warm Bukhara Terracotta Gold
OCHRE_BRIGHT = RGBColor(246, 215, 167)# #F6D7A7 — Light Ochre on Cobalt
OCHRE_SOFT = RGBColor(253, 248, 237)  # #FDF8ED
ROSE = RGBColor(190, 18, 60)          # #BE123C — Critical Signal / High Risk
ROSE_SOFT = RGBColor(255, 241, 242)
TRAVERTINE = RGBColor(245, 242, 235)  # #F5F2EB — Warm Travertine Paper Canvas
PAPER_ALT = RGBColor(250, 248, 243)   # #FAF8F3
WHITE = RGBColor(255, 255, 255)
INK = RGBColor(11, 25, 44)            # #0B192C
MUTED = RGBColor(75, 85, 99)          # #4B5563
SAND_BDR = RGBColor(227, 221, 209)    # #E3DDD1
LIGHT_TXT = RGBColor(209, 218, 230)

FONT = "Segoe UI"
FONT_SERIF = "Georgia"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def set_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def box(slide, l, t, w, h, fill_c, border_c=None, rounded=False, border_pt=1.0):
    st = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(st, l, t, w, h)
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_c
    if border_c:
        sh.line.color.rgb = border_c
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    if rounded and hasattr(sh, "adjustments") and len(sh.adjustments) > 0:
        sh.adjustments[0] = 0.06
    return sh


def txt(slide, l, t, w, h, text, size=14, bold=False, italic=False, color=INK, align=PP_ALIGN.LEFT, font_name=FONT):
    tb = slide.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb


def bullets(slide, l, t, w, h, items, size=12, color=MUTED, lead_color=COBALT, spacing=8):
    tb = slide.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(spacing)
        if isinstance(item, tuple):
            lead, body = item
            r1 = p.add_run()
            r1.text = "▪  " + lead + " "
            r1.font.name = FONT
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = lead_color
            r2 = p.add_run()
            r2.text = body
            r2.font.name = FONT
            r2.font.size = Pt(size)
            r2.font.color.rgb = color
        else:
            r = p.add_run()
            r.text = "▪  " + item
            r.font.name = FONT
            r.font.size = Pt(size)
            r.font.color.rgb = color
    return tb


def header(slide, num, rubric_tag, title):
    set_bg(slide, TRAVERTINE)
    # Top architectural bar (Cobalt + Malachite + Ochre)
    box(slide, Inches(0), Inches(0), Inches(13.333), Inches(0.09), COBALT)
    box(slide, Inches(0), Inches(0), Inches(2.4), Inches(0.09), MALACHITE)
    box(slide, Inches(2.4), Inches(0), Inches(0.55), Inches(0.09), OCHRE)

    # Editorial serif kicker + bold modern title
    txt(slide, Inches(0.65), Inches(0.30), Inches(11.5), Inches(0.28),
        rubric_tag, size=10.5, bold=True, italic=True, color=OCHRE, font_name=FONT_SERIF)
    txt(slide, Inches(0.65), Inches(0.60), Inches(12.0), Inches(0.55),
        title, size=23.5, bold=True, color=COBALT)
    box(slide, Inches(0.65), Inches(1.22), Inches(12.03), Inches(0.015), SAND_BDR)

    # Footer
    box(slide, Inches(0.65), Inches(7.02), Inches(12.03), Inches(0.012), SAND_BDR)
    txt(slide, Inches(0.65), Inches(7.08), Inches(9.8), Inches(0.28),
        "UACP — Unified Anti-Corruption Platform  •  Respublika, Buxoro viloyati va OTMlar tarmog‘i (Nizom 885-U)",
        size=9.5, color=MUTED)
    txt(slide, Inches(11.3), Inches(7.08), Inches(1.38), Inches(0.28),
        f"{num} / 10", size=9.5, bold=True, color=COBALT, align=PP_ALIGN.RIGHT)


# ==============================================================================
# SLAYD 1: EXECUTIVE COVER WITH BESPOKE BUKHARA ARCHITECTURAL ART
# ==============================================================================
s1 = prs.slides.add_slide(BLANK)
set_bg(s1, COBALT)
box(s1, Inches(0), Inches(0), Inches(0.18), Inches(7.5), OCHRE)
box(s1, Inches(8.15), Inches(0), Inches(5.183), Inches(7.5), COBALT_MID)
box(s1, Inches(8.15), Inches(0), Inches(0.03), Inches(7.5), MALACHITE)

txt(s1, Inches(0.75), Inches(0.65), Inches(7.1), Inches(0.32),
    "RESPUBLIKA • BUXORO VILOYATI • BUXDU STARTAP TANLOVI (885-U)",
    size=10.5, bold=True, color=OCHRE_BRIGHT)

txt(s1, Inches(0.75), Inches(1.20), Inches(7.1), Inches(0.36),
    "Davlat boshqaruvi, hududiy idoralar va OTMlar uchun yagona komplayens ekotizimi",
    size=13.5, italic=True, color=TEAL_LIGHT, font_name=FONT_SERIF)

txt(s1, Inches(0.75), Inches(1.60), Inches(7.1), Inches(0.95),
    "UACP", size=56, bold=True, color=WHITE)
txt(s1, Inches(0.75), Inches(2.55), Inches(7.1), Inches(0.55),
    "Unified Anti-Corruption Platform", size=22, bold=True, color=OCHRE_BRIGHT)
txt(s1, Inches(0.75), Inches(3.22), Inches(7.05), Inches(1.35),
    "O‘zbekiston Respublikasi (14 hudud, vazirliklar va 210+ OTM) hamda Buxoro viloyati muassasalarida korrupsiyaviy omillarni oldindan aniqlash, EXIF-tozalangan murojaatlarni qabul qilish va Smart COI nazoratiga ega Multi-Tenant MVP platforma.",
    size=13.2, color=LIGHT_TXT)

# Key Metrics Strip on Left
kpis = [
    ("3 Bo‘g‘inli MVP", "BuxDU • Buxoro • Respublika"),
    ("Zero-Trust", "8 ta rol • 9/9 Pytest sinovi"),
    ("Multi-Tenant", "14 hudud va 210+ muassasa"),
]
for i, (kv, kl) in enumerate(kpis):
    lx = Inches(0.75 + i * 2.38)
    box(s1, lx, Inches(4.78), Inches(2.22), Inches(0.88), COBALT_MID, border_c=MALACHITE, rounded=True)
    txt(s1, lx + Inches(0.12), Inches(4.88), Inches(1.98), Inches(0.32), kv, size=14, bold=True, color=TEAL_LIGHT)
    txt(s1, lx + Inches(0.12), Inches(5.23), Inches(1.98), Inches(0.32), kl, size=9.5, color=LIGHT_TXT)

# Author Card
box(s1, Inches(0.75), Inches(5.92), Inches(7.08), Inches(0.98), COBALT_MID, border_c=RGBColor(45, 75, 115), rounded=True)
txt(s1, Inches(0.98), Inches(6.05), Inches(6.6), Inches(0.28),
    "MUALLIF: AZIZBEK AZIMOV  •  BUXORO DAVLAT UNIVERSITETI", size=11.5, bold=True, color=OCHRE_BRIGHT)
txt(s1, Inches(0.98), Inches(6.38), Inches(6.6), Inches(0.35),
    "+998 (91) 401-12-81   |   azimovazizbek770@icloud.com   |   Dekabr 2026", size=11.5, color=WHITE)

# Right Column: Bespoke Architectural Artwork + Highlights
hero_art = r"c:\Programming\Antigravity\Corruption\frontend\public\art\buxdu-civic-hero.jpg"
if os.path.exists(hero_art):
    box(s1, Inches(8.48), Inches(0.65), Inches(4.52), Inches(2.72), TRAVERTINE, border_c=OCHRE, rounded=True)
    s1.shapes.add_picture(hero_art, Inches(8.56), Inches(0.73), width=Inches(4.36))

right_highlights = [
    ("Aqlli tahlil (Smart Copilot)", "To‘liqlik halqasi (0–100%), dublikatlar qidiruvi va 30 kunlik xavf radari"),
    ("Kriptografik anonimlik", "Argon2id maxfiy kalit, AES-256-GCM shifrlash va rasmlardan EXIF/GPS tozalash"),
    ("Tijoratlashtirishga tayyor", "BuxDU va Buxoro viloyati tajribasini Respublika OTMlariga eksport qilish"),
]
for i, (rt, rd) in enumerate(right_highlights):
    top = Inches(3.58 + i * 1.15)
    box(s1, Inches(8.48), top, Inches(4.52), Inches(1.0), COBALT, border_c=RGBColor(45, 75, 115), rounded=True)
    box(s1, Inches(8.48), top, Inches(0.08), Inches(1.0), OCHRE if i == 2 else MALACHITE)
    txt(s1, Inches(8.70), top + Inches(0.12), Inches(4.15), Inches(0.28), rt, size=12, bold=True, color=WHITE)
    txt(s1, Inches(8.70), top + Inches(0.42), Inches(4.15), Inches(0.48), rd, size=10.5, color=LIGHT_TXT)


# ==============================================================================
# SLAYD 2: MUAMMO VA BOZOR TALABI (NIZOM 2.1, 2.3 & 3-MEZON: TALAB — 25 BALL)
# ==============================================================================
s2 = prs.slides.add_slide(BLANK)
header(s2, 2, "01 • Muammo va Bozor talabi (Nizom 2.3-band va 3-mezon)", "Nima uchun O‘zbekistondagi 210+ OTMga yangi avlod platformasi zarur?")

problems = [
    ("01", "Anonimlikka ishonchsizlik va EXIF sizishi",
     "Oddiy Telegram-bot, ishonch telefoni va Google Form’larda IP-manzil, akkaunt yoki suratdagi telefon/GPS metama’lumotlari orqali talaba shaxsi fosh bo‘lish xavfi yuqori.", ROSE),
    ("02", "«Super-admin» va manfaatlar to‘qnashuvi",
     "An’anaviy tizimlarda IT-admin shikoyatni o‘chirib yuborishi, yoki murojaat o‘sha fakultet vakilining o‘ziga tekshirish uchun tushib qolishi (COI) mumkin.", OCHRE),
    ("03", "Faqat oqibat bilan ishlash (profilaktika yo‘qligi)",
     "Shikoyatlar alohida yig‘iladi, ammo qaysi jarayonda korrupsiyaviy omil takrorlanayotgani 5×5 Xavflar reyestri va chora-tadbirlar rejasiga bog‘lanmaydi.", COBALT),
    ("04", "Real bozor talabi (Buxoro va Respublika)",
     "ISO 37001 va komplayens-nazorat talablari barcha OTM va davlat idoralariga kiritilgan, biroq mahalliy, ko‘p-tilli va kriptografik himoyalangan tayyor milliy B2G platforma yo‘q.", MALACHITE),
]
for i, (num, pt, pd, col) in enumerate(problems):
    col_i = i % 2
    row_i = i // 2
    left = Inches(0.65 + col_i * 6.18)
    top = Inches(1.48 + row_i * 2.15)
    box(s2, left, top, Inches(5.85), Inches(1.92), WHITE, border_c=SAND_BDR, rounded=True)
    box(s2, left, top, Inches(0.1), Inches(1.92), col)
    txt(s2, left + Inches(0.26), top + Inches(0.16), Inches(0.6), Inches(0.4), num, size=17, bold=True, italic=True, color=col, font_name=FONT_SERIF)
    txt(s2, left + Inches(0.84), top + Inches(0.18), Inches(4.8), Inches(0.38), pt, size=14.5, bold=True, color=COBALT)
    txt(s2, left + Inches(0.26), top + Inches(0.66), Inches(5.38), Inches(1.12), pd, size=12, color=MUTED)

box(s2, Inches(0.65), Inches(5.90), Inches(12.03), Inches(0.90), COBALT, rounded=True)
txt(s2, Inches(0.92), Inches(6.10), Inches(11.5), Inches(0.5),
    "Maqsadimiz: BuxDUda sinovdan o‘tgan, korrupsiyaga sabab bo‘luvchi tizimli omillarni aniqlab bartaraf etuvchi milliy UACP ekotizimini joriy etish.",
    size=13.5, bold=True, color=WHITE)


# ==============================================================================
# SLAYD 3: YAXLIT ARXITEKTURA — 6 TA O'ZARO BOG'LANGAN MODUL
# ==============================================================================
s3 = prs.slides.add_slide(BLANK)
header(s3, 3, "02 • Yaxlit ekotizim (Nizom 1.2 va 2.1-bandlar)", "UACP — Murojaatdan tizimli profilaktikagacha 6 ta boshqaruv moduli")

modules = [
    ("1. Ochiq Fuqarolik Portali (UZ/RU/EN)", "Me’yoriy qoidalar, FAQ, choraklik tasdiqlangan hisobotlar va k=5 maxfiylik chegarasi bilan himoyalangan ochiq statistika.", MALACHITE),
    ("2. Kriptografik Murojaat Qabuli", "Ro‘yxatdan o‘tmasdan anonim (Argon2id kalit) va shaxsiy kabinet orqali yuborish, 5 ta dolzarb toifa hamda avtomatik EXIF/GPS tozalash.", COBALT),
    ("3. Smart Case Management", "Qat’iy holatlar avtomati (State Machine), SLA muddatlar nazorati, yopiq ichki qaydlar va arizachi bilan ikki tomonlama xavfsiz muloqot.", MALACHITE),
    ("4. 5×5 Korrupsiyaviy Xavflar Reyestri", "Jarayonlardagi xavflarni Ehtimol × Ta’sir (1–25 ball) interaktiv issiqlik matritsasida baholash va o‘zgarishlar tarixini yuritish.", OCHRE),
    ("5. Profilaktika Chora-Tadbirlari", "Har bir xavfni bartaraf etish bo‘yicha aniq mas’ul, muddat va bajarilish ko‘rsatkichiga ega antikorrupsiya yo‘l xaritasi.", COBALT),
    ("6. Rektorat Analitikasi va SHA-256 Audit", "Rahbariyat uchun shaxssizlantirilgan KPI va 30 kunlik xavf radari + Auditor uchun blokcheyn tamoyilidagi xesh-zanjir.", ROSE),
]
for i, (mt, md, col) in enumerate(modules):
    c = i % 3
    r = i // 3
    left = Inches(0.65 + c * 4.1)
    top = Inches(1.50 + r * 2.65)
    box(s3, left, top, Inches(3.83), Inches(2.42), WHITE, border_c=SAND_BDR, rounded=True)
    box(s3, left, top, Inches(3.83), Inches(0.09), col)
    txt(s3, left + Inches(0.22), top + Inches(0.24), Inches(3.4), Inches(0.55), mt, size=14, bold=True, color=COBALT)
    txt(s3, left + Inches(0.22), top + Inches(0.86), Inches(3.4), Inches(1.4), md, size=11.8, color=MUTED)


# ==============================================================================
# SLAYD 4: INTELLEKTUAL INNOVATSIYALAR (1- VA 2-MEZON: KREATIVLIK VA INNOVATSIYA — 50 BALL)
# ==============================================================================
s4 = prs.slides.add_slide(BLANK)
header(s4, 4, "03 • Mualliflik innovatsiyasi (1- va 2-mezonlar: Kreativlik va Originallik — 50 ball)", "Aqlli komplayens dvigateli: Inson o‘rniga hukm chiqarmaydigan AI-yordamchi")

smart_feats = [
    ("I. Jonli To‘liqlik Halqasi (0–100%)",
     "Murojaat yozilayotgan paytda bo‘lim, vaqt, aniq faktlar va dalillar yetarliligini hisoblaydi; «Boshqa» tanlansa ham matn mazmunidan aniq toifani tavsiya etadi.", MALACHITE),
    ("II. Smart Triage Copilot & Dublikat Qidiruvi",
     "3-gram kosinus o‘xshashlik algoritmi orqali takroriy yoki o‘zaro bog‘liq shikoyatlarni topadi hamda tahdid/bosim signallariga «Shoshilinch» ustuvorlik beradi.", COBALT),
    ("III. Aqlli Manfaatlar To‘qnashuvi (Smart COI)",
     "Agar tekshiruvchi xodim shikoyat tushgan fakultetda ishlasa, tizim buni avtomatik aniqlaydi va rasmiy yozma asos kiritilmaguncha biriktirishni bloklaydi.", OCHRE),
    ("IV. 30 Kunlik Tizimli Signallar Radari",
     "Bitta bo‘lim va jarayonda takrorlanayotgan murojaatlarni klasterlab, 1 bosish bilan Xavflar reyestriga profilaktik vazifa sifatida o‘tkazadi.", ROSE),
]
for i, (st, sd, col) in enumerate(smart_feats):
    col_i = i % 2
    row_i = i // 2
    left = Inches(0.65 + col_i * 6.18)
    top = Inches(1.48 + row_i * 2.12)
    box(s4, left, top, Inches(5.85), Inches(1.90), WHITE, border_c=SAND_BDR, rounded=True)
    box(s4, left, top, Inches(5.85), Inches(0.08), col)
    txt(s4, left + Inches(0.24), top + Inches(0.22), Inches(5.35), Inches(0.36), st, size=14.5, bold=True, color=COBALT)
    txt(s4, left + Inches(0.24), top + Inches(0.66), Inches(5.35), Inches(1.10), sd, size=12, color=MUTED)

box(s4, Inches(0.65), Inches(5.86), Inches(12.03), Inches(0.94), TEAL_SOFT, border_c=MALACHITE, rounded=True)
txt(s4, Inches(0.90), Inches(6.04), Inches(11.5), Inches(0.58),
    "Huquqiy-axloqiy kafolat (advisory_only = true): UACP sun’iy intellekti hech qachon xodimni «aybdor» deb topmaydi va «korrupsionerlar reytingi» tuzmaydi — u faqat komplayens mutaxassisiga tahliliy yordam beradi.",
    size=12.5, bold=True, color=COBALT)


# ==============================================================================
# SLAYD 5: RAQOBATBARDOSH USTUNLIK (TAQQOSLASH JADVALI)
# ==============================================================================
s5 = prs.slides.add_slide(BLANK)
header(s5, 5, "04 • Boshqa yechimlardan ustunligi", "Nima uchun UACP oddiy botlar va xorijiy tizimlardan ustun?")

box(s5, Inches(0.65), Inches(1.46), Inches(12.03), Inches(0.48), COBALT, rounded=True)
txt(s5, Inches(0.85), Inches(1.55), Inches(2.8), Inches(0.3), "TAQQOSLASH MEZONI", size=10.5, bold=True, color=WHITE)
txt(s5, Inches(3.75), Inches(1.55), Inches(3.85), Inches(0.3), "TELEGRAM-BOT / GOOGLE FORMA / ESKI TIZIM", size=10.5, bold=True, color=OCHRE_BRIGHT)
txt(s5, Inches(7.75), Inches(1.55), Inches(4.8), Inches(0.3), "UACP PLATFORMASI (BIZNING STARTAP)", size=10.5, bold=True, color=TEAL_LIGHT)

comp_rows = [
    ("Anonimlik va fotodalillar", "Telegram ID/IP ko‘rinadi, rasmda telefon va GPS qoladi", "IP yozilmaydi, Argon2id xesh + serverda EXIF/GPS avtomatik tozalanadi"),
    ("Hokimiyatlar bo‘linishi", "IT-admin yoki rahbar barcha xabarlarni o‘qiy va o‘chira oladi", "Zero-Trust: na IT-admin, na Rektorat shikoyat matniga kira oladi (403)"),
    ("Manfaatlar to‘qnashuvi", "Shikoyat o‘sha bo‘lim xodimining o‘ziga tushib qolishi mumkin", "Smart COI Guard bir xil bo‘limni avtomatik tutadi va izoh talab qiladi"),
    ("Audit ishonchliligi", "Oddiy ma’lumotlar bazasi — yozuvni izsiz o‘zgartirish mumkin", "SHA-256 kriptografik xesh-zanjir — 1 ta harf o‘zgarsa Auditor fosh etadi"),
    ("Tizimli profilaktika", "Faqat «shikoyat qutisi», korrupsiya sabablari tahlil qilinmaydi", "30 kunlik Xavf radari + 5×5 Xavflar reyestri + Chora-tadbirlar rejasi"),
    ("Intellektual mulk va narx", "Xorijiy SaaS (Navex/EQS) yiliga $15,000+ va ma’lumot chet elda", "100% mahalliy mualliflik kodi (DGU tayyor), O‘zR serverlarida va 5x arzon"),
]
for idx, (m, old, uacp) in enumerate(comp_rows):
    top = Inches(2.02 + idx * 0.80)
    bg = WHITE if idx % 2 == 0 else PAPER_ALT
    box(s5, Inches(0.65), top, Inches(12.03), Inches(0.72), bg, border_c=SAND_BDR, rounded=True)
    txt(s5, Inches(0.85), top + Inches(0.18), Inches(2.8), Inches(0.4), m, size=11.5, bold=True, color=COBALT)
    txt(s5, Inches(3.75), top + Inches(0.15), Inches(3.85), Inches(0.46), old, size=11, color=MUTED)
    txt(s5, Inches(7.75), top + Inches(0.13), Inches(4.80), Inches(0.48), "✓  " + uacp, size=11, bold=True, color=MALACHITE)


# ==============================================================================
# SLAYD 6: ZERO-TRUST VA 8 TA ROL IZOLYATSIYASI (RBAC)
# ==============================================================================
s6 = prs.slides.add_slide(BLANK)
header(s6, 6, "05 • Zero-Trust Boshqaruv Modeli (Nizom 4.3-band tamoyillari)", "8 ta rolning qat’iy ajratilishi — tizimda «cheksiz huquqli admin» yo‘q")

roles = [
    ("1. Mehmon (Anonim arizachi)", "Ro‘yxatdan o‘tmasdan murojaat va EXIF-tozalangan dalil yuboradi, 24 belgili kalit bilan muloqot qiladi."),
    ("2. Talaba va 3. Xodim", "Shaxsiy kabinetdan yuboradi; shaxsiy ma’lumotlar alohida shifrlangan Identity Vault seyfida saqlanadi."),
    ("4. KQKBB Mutaxassisi", "Smart Copilot yordamida saralaydi, COI tekshirib ijrochi biriktiradi, xavflar va profilaktikani yuritadi."),
    ("5. Mas’ul Ijrochi (Caseworker)", "Faqat o‘ziga biriktirilgan ishni ko‘radi; arizachi shaxsini (Identity Vault) ochish huquqiga ega emas."),
    ("6. Xavf Egasi (Bo‘lim rahbari)", "5×5 Xavflar reyestri va profilaktik chora-tadbirlar ijrosiga javob beradi; shikoyatlarni ko‘rmaydi."),
    ("7. Rektorat (Rahbariyat)", "4 ta strategik KPI va 30 kunlik tizimli signallar radarini ko‘radi — individual ishlardan ajratilgan."),
    ("8. Tizim Admini va Mustaqil Auditor", "Admin faqat foydalanuvchi va lug‘atlarni sozlaydi (ishlarni ko‘rmaydi!); Auditor SHA-256 xesh-zanjir butunligini tekshiradi."),
]
for idx, (rn, rd) in enumerate(roles):
    c = idx % 2
    r = idx // 2
    left = Inches(0.65 + c * 6.18)
    top = Inches(1.48 + r * 1.32)
    w = Inches(12.03) if idx == 6 else Inches(5.85)
    highlight = idx in (5, 6)
    box(s6, left, top, w, Inches(1.15), OCHRE_SOFT if idx == 6 else WHITE, border_c=OCHRE if idx == 6 else SAND_BDR, rounded=True)
    txt(s6, left + Inches(0.22), top + Inches(0.14), w - Inches(0.45), Inches(0.32), rn, size=13, bold=True, color=MALACHITE if highlight else COBALT)
    txt(s6, left + Inches(0.22), top + Inches(0.48), w - Inches(0.45), Inches(0.56), rd, size=11.3, color=INK if idx == 6 else MUTED)


# ==============================================================================
# SLAYD 7: KRIPTOGRAFIK XAVFSIZLIK VA INTELLEKTUAL MULK (NIZOM 2.1)
# ==============================================================================
s7 = prs.slides.add_slide(BLANK)
header(s7, 7, "06 • Kiberxavfsizlik va Intellektual Mulk (Nizom 2.1-band)", "OWASP xavfsizlik standartlari, qonunchilik va 100% mualliflik arxitekturasi")

# Left Card: Cryptographic Defense
box(s7, Inches(0.65), Inches(1.48), Inches(5.88), Inches(5.22), WHITE, border_c=SAND_BDR, rounded=True)
box(s7, Inches(0.65), Inches(1.48), Inches(5.88), Inches(0.09), COBALT)
txt(s7, Inches(0.90), Inches(1.72), Inches(5.4), Inches(0.38), "Ko‘p qatlamli kriptografik himoya", size=15.5, bold=True, color=COBALT)
bullets(s7, Inches(0.90), Inches(2.22), Inches(5.35), Inches(4.3), [
    ("AES-256-GCM + Identity Vault:", "Murojaat matni va shaxsga doir ma’lumotlar alohida shifrlanadi; shaxsni har bir ochish auditga muhrlanadi."),
    ("Argon2id + 160-bit TOTP MFA:", "Maxfiy kodlar qayta tiklanmas xeshda; mas’ul rollar uchun ikki bosqichli MFA va 5 xatodan so‘ng bloklash."),
    ("Pillow EXIF/GPS Scrubber:", "Yuklangan fotosuratlar qayta kodlanib, kamera modeli va geolokatsiya belgilari butunlay o‘chiriladi."),
    ("CSRF, Magic-Byte va Thread-Lock:", "Doimiy vaqtli CSRF tekshiruvi, fayl sarlavhasi filtri va parallel tranzaksiyalarda buzilmas SHA-256 zanjiri."),
], size=11.8, color=MUTED, spacing=10)

# Right Card: Vault Art + Legal & IP Compliance
box(s7, Inches(6.80), Inches(1.48), Inches(5.88), Inches(5.22), WHITE, border_c=SAND_BDR, rounded=True)
box(s7, Inches(6.80), Inches(1.48), Inches(5.88), Inches(0.09), MALACHITE)
vault_art = r"c:\Programming\Antigravity\Corruption\frontend\public\art\cryptographic-vault-art.jpg"
if os.path.exists(vault_art):
    s7.shapes.add_picture(vault_art, Inches(7.05), Inches(1.70), height=Inches(1.65))
txt(s7, Inches(9.45), Inches(1.78), Inches(3.0), Inches(1.5),
    "Intellektual mulk va O‘zR qonunchiligiga to‘liq moslik",
    size=14.5, bold=True, color=COBALT)
bullets(s7, Inches(7.05), Inches(3.52), Inches(5.35), Inches(3.0), [
    ("Intellektual mulk huquqi (Nizom 2.1):", "100% original dasturiy kod va dizayn; Adliya vazirligida EHM dasturi (DGU) guvohnomasini olishga tayyor."),
    ("Ma’lumotlar lokalizatsiyasi (O‘RQ-547):", "Tashqi bulutlarga bog‘liq emas — to‘liq BuxDU va O‘zR ichki serverlarida (On-Premise) ishlaydi."),
    ("Manfaatlar to‘qnashuvi qonuni:", "2024-yilgi O‘RQ-931 qonuni talablari dasturiy kod darajasida avtomatlashtirilgan."),
], size=11.8, color=MUTED, spacing=9)


# ==============================================================================
# SLAYD 8: ISHLAYDIGAN MVP VA BUXORO AKADEMIK DIZAYNI (NIZOM 2.1)
# ==============================================================================
s8 = prs.slides.add_slide(BLANK)
header(s8, 8, "07 • Tayyor ishlaydigan mahsulot — MVP (Nizom 2.1-band)", " «Buxoro akademik modernizmi» uslubidagi jonli veb-platforma va 100% sinov")

ui_hero = r"C:\Users\TGM\.gemini\antigravity\brain\0cb1f9a5-1cf6-45de-9359-ee8fafae9191\browser_evidence\c24e67f5-5cd0-4aaa-a011-5c146bb850d8\final_step_29.png"
ui_copilot = r"C:\Users\TGM\.gemini\antigravity\brain\0cb1f9a5-1cf6-45de-9359-ee8fafae9191\browser_evidence\88a8f2f0-30d7-44a0-861a-69b4659e1848\final_step_29.png"

box(s8, Inches(0.65), Inches(1.46), Inches(7.75), Inches(5.28), WHITE, border_c=SAND_BDR, rounded=True)
if os.path.exists(ui_hero):
    s8.shapes.add_picture(ui_hero, Inches(0.80), Inches(1.58), width=Inches(7.45))
txt(s8, Inches(0.80), Inches(6.36), Inches(7.45), Inches(0.28),
    "Jonli MVP: Buxoro me’moriy arkasi, Girih geometriyasi va 3 tilli (UZ / RU / EN) mualliflik interfeysi",
    size=10.5, bold=True, color=COBALT, align=PP_ALIGN.CENTER)

box(s8, Inches(8.62), Inches(1.46), Inches(4.06), Inches(5.28), COBALT, rounded=True)
txt(s8, Inches(8.86), Inches(1.70), Inches(3.6), Inches(0.38), "Muhandislik ko‘rsatkichlari", size=15.5, bold=True, color=OCHRE_BRIGHT)
bullets(s8, Inches(8.86), Inches(2.20), Inches(3.6), Inches(4.35), [
    ("Backend:", "Python 3.11, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16 (18+ jadval)."),
    ("Frontend:", "React 19, TypeScript, Vite 8, SVG interaktiv 5×5 matritsa va halqalar."),
    ("8 / 8 Avtotest (Pytest):", "RBAC, MFA, Argon2id, EXIF tozalash, Smart COI, CSRF va SHA-256 zanjiri 100% o‘tgan."),
    ("Production Infra:", "Docker Compose, Nginx TLS xavfsizlik sarlavhalari va pg_dump zahira skriptlari tayyor."),
    ("20+ Texnik Hujjat:", "Arxitektura, xavfsizlik auditi, maxfiylik va QA hisobotlari to‘liq yozilgan."),
], size=11.5, color=WHITE, lead_color=TEAL_LIGHT, spacing=9)


# ==============================================================================
# SLAYD 9: IJTIMOIY-IQTISODIY SAMARA VA TIJORATLASHTIRISH (4-MEZON — 25 BALL & NIZOM 5.3)
# ==============================================================================
s9 = prs.slides.add_slide(BLANK)
header(s9, 9, "08 • Tijoratlashtirish va Samaradorlik (4-mezon — 25 ball va Nizom 5.3-bandi)", "BuxDUdan Buxoro viloyati va 210+ OTMga kengayuvchi B2G SaaS biznes-modeli")

phases = [
    ("1-BOSQICH (1-oy)", "BuxDU Pilot Sinovi", "Yuridik matnlar va SLA tasdig‘i; BuxDU ichki serverida KQKBB bilan amaliy ishga tushirish.", MALACHITE),
    ("2-BOSQICH (2–3-oy)", "DGU va To‘liq Joriy Etish", "Adliya vazirligi EHM guvohnomasi (DGU); barcha fakultetlar bo‘yicha 5×5 xavf xaritasi.", COBALT),
    ("3-BOSQICH (4–6-oy)", "Buxoro Viloyati (Nizom 2.3)", "Buxorodagi 10+ OTM, texnikum va davlat tashkilotlarini Multi-Tenant tarzda ulash.", OCHRE),
    ("4-BOSQICH (7–12-oy)", "Respublika Eksporti", "Oliy ta’lim vazirligi doirasida 210+ OTM uchun yagona milliy komplayens standartiga aylantirish.", COBALT_MID),
]
for i, (pt, ph, pd, col) in enumerate(phases):
    left = Inches(0.65 + i * 3.08)
    box(s9, left, Inches(1.48), Inches(2.85), Inches(2.48), WHITE, border_c=SAND_BDR, rounded=True)
    box(s9, left, Inches(1.48), Inches(2.85), Inches(0.38), col)
    txt(s9, left + Inches(0.10), Inches(1.54), Inches(2.65), Inches(0.26), pt, size=10, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txt(s9, left + Inches(0.16), Inches(1.98), Inches(2.53), Inches(0.38), ph, size=12.5, bold=True, color=COBALT)
    txt(s9, left + Inches(0.16), Inches(2.40), Inches(2.53), Inches(1.42), pd, size=11, color=MUTED)

box(s9, Inches(0.65), Inches(4.20), Inches(12.03), Inches(2.55), COBALT, rounded=True)
txt(s9, Inches(0.92), Inches(4.38), Inches(11.5), Inches(0.34),
    "IQTISODIY SAMARADORLIK VA MOLIYALASHTIRISH MODELI (NIZOM 2.1 VA 5.3-BANDLARIGA MUVOFIQ)",
    size=12.5, bold=True, color=OCHRE_BRIGHT)

biz_cards = [
    ("BuxDU (Tayanch OTM)", "0 SO‘M (BEPUL)", "Nizom 5.3-bandi asosida Universitet innovatsion jamg‘armasi ko‘magida to‘liq joriy etiladi"),
    ("B2G Yillik Litsenziya", "28 mln so‘m / yil", "Oyiga ~2.3 mln so‘m — xorijiy analoglardan 6 barobar, 1 ta shtat birligidan 3 barobar arzon"),
    ("1-Yillik Tijoriy Natija", "840 mln so‘m / yil", "30 ta OTM va tashkilot (14% bozor) • Ko‘rib chiqish tezligi 3x oshadi • Qoplash: 5 oy"),
]
for i, (bt, bv, bd) in enumerate(biz_cards):
    left = Inches(0.92 + i * 3.92)
    box(s9, left, Inches(4.84), Inches(3.68), Inches(1.66), COBALT_MID, border_c=MALACHITE if i == 0 else RGBColor(45, 75, 115), rounded=True)
    txt(s9, left + Inches(0.18), Inches(4.96), Inches(3.32), Inches(0.26), bt, size=11, bold=True, color=LIGHT_TXT)
    txt(s9, left + Inches(0.18), Inches(5.26), Inches(3.32), Inches(0.40), bv, size=17.5, bold=True, color=TEAL_LIGHT)
    txt(s9, left + Inches(0.18), Inches(5.72), Inches(3.32), Inches(0.66), bd, size=10.2, color=LIGHT_TXT)


# ==============================================================================
# SLAYD 10: BAHOLASH MEZONLARIGA MOSLIK (100 BALL) VA XULOSA
# ==============================================================================
s10 = prs.slides.add_slide(BLANK)
set_bg(s10, COBALT)
box(s10, Inches(0), Inches(0), Inches(13.333), Inches(0.12), OCHRE)

txt(s10, Inches(0.85), Inches(0.72), Inches(11.6), Inches(0.35),
    "NIZOM 2-ILOVASI: 100 BALLIK BAHOLASH MEZONLARIGA TO‘LIQ JAVOB",
    size=11.5, bold=True, color=OCHRE_BRIGHT, align=PP_ALIGN.CENTER)
txt(s10, Inches(0.85), Inches(1.12), Inches(11.6), Inches(0.72),
    "Shaffof universitet — Buxoro davlat universitetidan boshlanadi!",
    size=34, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

rubric_cards = [
    ("1-Mezon • Kreativlik (25 ball)", "Buxoro akademik modernizmi dizayni, mualliflik arxitektura tasvirlari, jonli SVG to‘liqlik halqasi va 5×5 interaktiv matritsa."),
    ("2-Mezon • Originallik (25 ball)", "Zero-Trust 8 ta rol, EXIF/GPS tozalash, Smart COI nazorati, dublikatlar qidiruvi va SHA-256 o‘zgarmas audit zanjiri."),
    ("3-Mezon • Bozor talabi (25 ball)", "Buxoro viloyati va O‘zbekistondagi 210+ OTM hamda davlat tashkilotlarining komplayens-nazorat ehtiyoji uchun tayyor mahsulot."),
    ("4-Mezon • Joriy etish (25 ball)", "100% ishlaydigan MVP (8/8 avtotest, Docker), B2G SaaS tijoratlashtirish modeli va DGU intellektual mulk tayyorgarligi."),
]
for i, (rt, rd) in enumerate(rubric_cards):
    c = i % 2
    r = i // 2
    left = Inches(0.85 + c * 5.95)
    top = Inches(2.12 + r * 1.48)
    box(s10, left, top, Inches(5.68), Inches(1.30), COBALT_MID, border_c=MALACHITE, rounded=True)
    txt(s10, left + Inches(0.22), top + Inches(0.14), Inches(5.24), Inches(0.32), rt, size=13.5, bold=True, color=TEAL_LIGHT)
    txt(s10, left + Inches(0.22), top + Inches(0.50), Inches(5.24), Inches(0.68), rd, size=11.2, color=WHITE)

box(s10, Inches(1.85), Inches(5.36), Inches(9.633), Inches(1.42), COBALT_MID, border_c=OCHRE, rounded=True)
txt(s10, Inches(2.05), Inches(5.52), Inches(9.23), Inches(0.36),
    "E’TIBORINGIZ UCHUN RAHMAT! JONLI MVP PLATFORMANI HOZIROQ NAMOYISH ETISHGA TAYYORMAN",
    size=13, bold=True, color=OCHRE_BRIGHT, align=PP_ALIGN.CENTER)
txt(s10, Inches(2.05), Inches(5.98), Inches(9.23), Inches(0.48),
    "Azizbek Azimov   |   +998 (91) 401-12-81   |   azimovazizbek770@icloud.com",
    size=13.5, color=WHITE, align=PP_ALIGN.CENTER)

out = r"c:\Programming\Antigravity\Corruption\UACP_BuxDU_Taqdimot.pptx"
prs.save(out)
print(f"SUCCESS: Saved {len(prs.slides)} slides to {out}")
