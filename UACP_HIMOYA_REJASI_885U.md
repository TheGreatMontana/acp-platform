# UACP (BuxDU) — 885-U-sonli Buyruq (Nizom) va 100 Ballik Mezonlar Bo‘yicha Himoya Qo‘llanmasi

- **Asos:** Buxoro davlat universiteti rektorining **2026-yil 7-dekabrdagi 885-U-sonli buyrug‘i** (1-ilova — *Nizom*, 2-ilova — *Baholash mezonlari: 100 ball*).
- **Taqdimot fayli:** `UACP_BuxDU_Taqdimot.pptx` (**aniq 10 ta slayd** — Nizom 3.2-bandiga 100% mos, yangi *«Buxoro akademik modernizmi»* dizayni va jonli MVP skrinshoti bilan).
- **1 bosishda ishga tushirish (komissiya oldida):** `run_uacp.bat` faylini ikki marta bosing → Backend (`:8000`) + Frontend (`:5173`) avtomatik yonadi va brauzerda ochiladi.

---

## 1. Baholash Mezonlari (4 × 25 = 100 Ball) Bo‘yicha Bizning Ustunliklarimiz

1. **Loyiha muallifining kreativligi, ijodkorligi (`0–25 ball`):**
   - Shunchaki «shikoyat qutisi» emas, balki Buxoro me’moriy arkasi va Girih geometriyasini zamonaviy Shveytsariya tipografikasi bilan uyg‘unlashtirgan **mualliflik dizayni** (`UZ / RU / EN`).
   - Jonli to‘liqlik halqasi (`0–100%`), interaktiv `5×5` xavflar matritsasi va foydalanuvchini qo‘rqitmaydigan ergonomika.
2. **Loyihaning originalligi, asoslanganligi, g‘oyaning innovatsionligi (`0–25 ball`):**
   - **Zero-Trust 8 ta rol izolyatsiyasi:** na IT-administrator, na Rektorat shikoyat matni va muallif shaxsini ko‘ra olmaydi (`403 Forbidden`).
   - **Pillow EXIF/GPS Scrubber:** talaba yuklagan rasm metama’lumotlari (telefon modeli va GPS) serverda avtomatik o‘chiriladi.
   - **Smart Triage Copilot + Smart COI Guard:** sun’iy intellekt insonni aybdor deb topmaydi (`advisory_only = true`), balki to‘liqlik, shoshilinchlik, dublikatlar (`3-gram cosine similarity`) va bir xil fakultet manfaatlar to‘qnashuvini tutadi.
   - **SHA-256 kriptografik audit zanjiri:** ma’lumotlar bazasida 1 ta belgi o‘zgarsa ham mustaqil Auditor buni darhol fosh etadi.
3. **Loyiha yakunida erishiladigan natijalarga talabning mavjudligi (`0–25 ball`):**
   - O‘zR «Manfaatlar to‘qnashuvi to‘g‘risida»gi Qonuni (O‘RQ-931), «Shaxsga doir ma’lumotlar to‘g‘risida»gi Qonun (O‘RQ-547) va ISO 37001 talablari asosida Buxoro viloyatidagi barcha ta’lim va davlat muassasalari hamda O‘zbekistondagi **210+ OTM** uchun tayyor yechim (tashkilotlar jadvali `Multi-Tenant` qilib qurilgan).
4. **Ijtimoiy-iqtisodiy ahamiyati, natijadorligi va joriy qilinish imkoniyati (`0–25 ball`):**
   - **Tayyor ishlaydigan MVP** (`8/8` avtomatik xavfsizlik testi, Docker Compose, Nginx, zahira nusxa skriptlari va 20+ texnik hujjat `docs/` ichida — Nizom 3.3-bandi bo‘yicha komissiya so‘rasa darhol ko‘rsatiladi).
   - **Nizom 5.3-bandi taklifi:** BuxDU uchun **0 so‘m** (Universitet innovatsion jamg‘armasi doirasida pilot joriy etish), boshqa OTMlar uchun yillik **28 mln so‘m** B2G SaaS litsenziya (xorijiy analoglardan 6 barobar arzon).

---

## 2. Komissiya Yig‘ilishida 2 Daqiqalik Jonli Namoyish Ssenariysi (Nizom 4.4-band)

1. **Anonim murojaat va Aqlli halqa (`30 soniya`):**
   - Bosh sahifani ko‘rsating → `Murojaat yuborish` → Toifani ataylab **«Boshqa»** tanlang va imtihonda pul/tahdid haqida 1–2 gap yozing.
   - Komissiyaga **jonli SVG to‘liqlik halqasi (`80%`)** va tizim o‘zi *«Tavsiya etilgan toifa: Poraxo‘rlik / tamagirlik»* deb taklif qilganini ko‘rsating. Rasm biriktirib yuboring → bir martalik kriptografik kalit va `EXIF/GPS tozalandi` belgisini ko‘rsating.
2. **KQKBB Mutaxassisi va Smart COI (`40 soniya`):**
   - `Kirish` → `unit@demo.buxdu.uz` (2 bosqichli **TOTP MFA** bilan kiring).
   - Yangi kelgan ishni oching: **Smart Triage Copilot** (`Shoshilinch signal`), o‘xshash ishlar va **Manfaatlar to‘qnashuvi nazorati**ni ko‘rsating.
3. **Zero-Trust va SHA-256 Audit isboti (`30 soniya`):**
   - `Rektorat` (`rector@demo.buxdu.uz`) yoki `Admin` (`admin@demo.buxdu.uz`) ga kirib, ularda shikoyatlar ro‘yxati umuman yo‘qligini (faqat 30 kunlik **Tizimli xavflar radari** va KPI borligini) ko‘rsating.
   - `Auditor` (`auditor@demo.buxdu.uz`) ga kirib, yashil **«Audit xesh-zanjiri butun va o‘zgarmagan»** muhrini ko‘rsating.
