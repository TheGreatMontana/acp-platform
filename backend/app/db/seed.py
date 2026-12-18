"""Idempotent database seeder for BuxDU (v1) with synthetic DEV_DEFAULT dictionaries & accounts."""
from datetime import timedelta
from sqlalchemy.orm import Session

from app.core.security import encrypt_field, generate_totp_secret, hash_password, utc_now
from app.db.models import (
    ActionPlan,
    ComplaintCategory,
    Department,
    Organization,
    Permission,
    PreventiveMeasure,
    PublicContent,
    PublicReport,
    RiskAssessment,
    RiskRegister,
    Role,
    RolePermission,
    SystemSetting,
    User,
    UserRole,
)

PERMISSIONS = [
    ("public.read", "View public portal and anonymized statistics"),
    ("intake.submit_identified", "Submit identified complaint"),
    ("cases.read_own", "Read own identified complaints and authorized replies"),
    ("cases.read_assigned", "Read and work on actively assigned cases"),
    ("cases.triage_and_assign", "Triage queue, COI check, assign/transfer cases"),
    ("cases.update_status", "Transition case statuses with reason"),
    ("cases.read_internal_notes", "Read and write internal staff notes"),
    ("complaints.view_identity", "Audited read of identified complainant identity vault"),
    ("attachments.download", "Download clean verified case attachments"),
    ("risks.read", "Read corruption risk register and assessments"),
    ("risks.manage", "Create and assess corruption risks"),
    ("action_plans.read", "Read anti-corruption action plans"),
    ("action_plans.manage", "Manage action plans and preventive measures"),
    ("analytics.read_aggregated", "View aggregated management analytics"),
    ("public_reports.publish", "Publish verified anonymized public reports"),
    ("system.manage_users_roles", "Manage users and role assignments (NO case content access)"),
    ("system.manage_dictionaries", "Manage departments, categories, SLAs, public content, settings"),
    ("audit.read_and_export", "Read immutable audit logs, security events, and verify hash chain"),
]

ROLE_MATRIX = {
    "student": ("Talaba", "Студент", "Student", False, ["public.read", "intake.submit_identified", "cases.read_own"]),
    "employee": ("Xodim / O‘qituvchi", "Сотрудник / Преподаватель", "Employee / Faculty", False, ["public.read", "intake.submit_identified", "cases.read_own"]),
    "caseworker": ("Mas‘ul ijrochi", "Ответственный исполнитель", "Caseworker", False, [
        "public.read", "intake.submit_identified", "cases.read_own",
        "cases.read_assigned", "cases.update_status", "cases.read_internal_notes",
        "attachments.download", "risks.read", "action_plans.read",
    ]),
    "anticorruption_unit": ("Korrupsiyaga qarshi bo‘lim", "Антикоррупционное подразделение", "Anti-Corruption Unit", True, [
        "public.read", "intake.submit_identified", "cases.read_own",
        "cases.read_assigned", "cases.triage_and_assign", "cases.update_status",
        "cases.read_internal_notes", "complaints.view_identity", "attachments.download",
        "risks.read", "risks.manage", "action_plans.read", "action_plans.manage",
        "analytics.read_aggregated", "public_reports.publish",
    ]),
    "management": ("Rahbariyat", "Руководство", "University Management", True, [
        "public.read", "analytics.read_aggregated", "risks.read", "action_plans.read",
    ]),
    "admin": ("Tizim administratori", "Администратор системы", "System Administrator", True, [
        "public.read", "system.manage_users_roles", "system.manage_dictionaries",
    ]),
    "auditor": ("Tizim auditori", "Системный аудитор", "System Auditor", True, [
        "public.read", "audit.read_and_export", "risks.read", "action_plans.read", "analytics.read_aggregated",
    ]),
}

# Fixed synthetic 160-bit dev TOTP secret for deterministic dev/test MFA verification
DEV_TOTP_SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"


def _ensure_federation_tenants(db: Session) -> None:
    """Idempotently seeds Bukhara Regional and Republic of Uzbekistan multi-tenant contours (Nizom 1.2 & 2.3)."""
    unit_role = db.query(Role).filter(Role.code == "anticorruption_unit").first()
    if not unit_role:
        return

    tenants_spec = [
        {
            "slug": "buxoro-viloyati",
            "name_uz": "Buxoro viloyati davlat va ta’lim muassasalari tarmog‘i",
            "name_ru": "Региональный контур Бухарской области (госорганы и вузы)",
            "name_en": "Bukhara Region Public & Higher-Ed Compliance Network",
            "officer_email": "region.unit@demo.buxoro.uz",
            "officer_name": "Buxoro Viloyati Komplayens Markazi",
            "depts": [
                ("BUX_OTM", "Buxoro viloyati OTM va texnikumlari (Demo)", "Вузы и техникумы Бухарской области (Демо)", "Bukhara Region Universities & Colleges (Demo)"),
                ("BUX_HOK", "Mahalliy hokimlik va davlat xizmatlari (Demo)", "Местные хокимияты и госуслуги (Демо)", "Local Governance & Public Services (Demo)"),
                ("BUX_XARID", "Davlat xaridlari va qurilish nazorati (Demo)", "Госзакупки и строительный контроль (Демо)", "Public Procurement & Construction (Demo)"),
                ("BUX_TIB", "Sog‘liqni saqlash va ijtimoiy soha (Demo)", "Здравоохранение и соцсфера области (Демо)", "Regional Healthcare & Social Sector (Demo)"),
            ],
            "cats": [
                ("bribery_extortion", "Pora / tamagirlik", "Взятка / вымогательство", "Bribery / Extortion", 15),
                ("pressure_retaliation", "Bosim / xabar berganlik uchun ta’qib", "Давление / преследование заявителя", "Pressure / Retaliation", 10),
                ("unfair_assessment_coi", "Manfaatlar to‘qnashuvi va tanish-bilishchilik", "Конфликт интересов и фаворитизм", "Conflict of Interest & Nepotism", 15),
                ("unauthorized_collections", "Noqonuniy yig‘imlar va davlat xaridi buzilishi", "Незаконные сборы и нарушения госзакупок", "Illegal Collections & Procurement Abuse", 15),
                ("other", "Boshqa", "Другое", "Other", 15),
            ],
            "news": (
                "Buxoro viloyati tashkilotlari uchun yagona komplayens tarmog‘i (Sinov)",
                "Единый антикоррупционный контур организаций Бухарской области (Тест)",
                "Unified Anti-Corruption Network for Bukhara Region Institutions (Test)",
                "BuxDU bazasida ishlab chiqilgan UACP platformasi viloyatdagi ta’lim, tibbiyot va davlat xizmatlari idoralarida korrupsiyaviy omillarni oldindan aniqlash imkonini beradi.",
                "Платформа UACP позволяет выявлять и устранять системные коррупционные риски в образовательных, медицинских и государственных учреждениях Бухарской области.",
                "Developed at BuxDU, UACP enables proactive corruption risk detection across educational, healthcare, and public administration bodies in Bukhara Region.",
            ),
            "risk_proc": "Hududiy davlat xaridlari va tender komissiyalarida manfaatlar to‘qnashuvi (Demo)",
            "plan_title": "Buxoro viloyati 2026–2027 hududiy profilaktika dasturi (Demo)",
            "report_title": (
                "Buxoro viloyati yig‘ma shaffoflik hisoboti — 2026-Q4 (Sintetik)",
                "Сводный отчёт прозрачности по Бухарской области — 2026-Q4 (Синтетический)",
                "Bukhara Region Consolidated Transparency Report — Q4 2026 (Synthetic)",
            ),
            "report_stats": {"total_received": 34, "closed": 27, "in_progress": 7, "note": "SYNTHETIC_DEV_DATA"},
        },
        {
            "slug": "uz-respublika",
            "name_uz": "O‘zbekiston Respublikasi yagona antikorrupsiya tarmog‘i (14 hudud)",
            "name_ru": "Республиканский контур Республики Узбекистан (14 регионов и ведомства)",
            "name_en": "Republic of Uzbekistan National Anti-Corruption Network (14 Regions)",
            "officer_email": "republic.unit@demo.gov.uz",
            "officer_name": "Respublika Komplayens Muvofiqlashtiruvchisi",
            "depts": [
                ("UZ_EDU", "Oliy va kasbiy ta’lim muassasalari (210+ OTM, Demo)", "Высшие учебные заведения Республики (210+ вузов, Демо)", "Higher Education Institutions (210+ HEIs, Demo)"),
                ("UZ_MIN", "Vazirliklar, agentliklar va davlat qo‘mitalari (Demo)", "Министерства, агентства и ведомства (Демо)", "Ministries & State Agencies (Demo)"),
                ("UZ_PROC", "Respublika davlat xaridlari va subsidiyalar (Demo)", "Государственные закупки и субсидии РУз (Демо)", "National Public Procurement & Subsidies (Demo)"),
                ("UZ_REG_CENTER", "Toshkent, Samarqand va Markaziy hududlar (Demo)", "Ташкентский, Самаркандский и Центральный округ (Демо)", "Tashkent, Samarkand & Central Regions (Demo)"),
                ("UZ_REG_VALLEY", "Farg‘ona vodiysi va Janubiy hududlar (Demo)", "Ферганская долина и Южные регионы (Демо)", "Fergana Valley & Southern Regions (Demo)"),
                ("UZ_REG_WEST", "Qoraqalpog‘iston Resp., Buxoro, Navoiy va Xorazm (Demo)", "Каракалпакстан, Бухара, Навои и Хорезм (Демо)", "Karakalpakstan, Bukhara, Navoi & Khorezm (Demo)"),
            ],
            "cats": [
                ("bribery_extortion", "Pora / mansab mavqeini suiiste’mol qilish", "Взятка / злоупотребление должностными полномочиями", "Bribery / Abuse of Office", 15),
                ("pressure_retaliation", "Xabar beruvchiga bosim va ta’qib", "Давление и преследование информатора", "Whistleblower Retaliation & Pressure", 10),
                ("unfair_assessment_coi", "Manfaatlar to‘qnashuvi (O‘RQ-931) va nepotizm", "Конфликт интересов (ЗРУ-931) и непотизм", "Conflict of Interest & Nepotism", 15),
                ("unauthorized_collections", "Davlat xaridlari, tender va byudjet qoidabuzarligi", "Нарушения в госзакупках, тендерах и бюджете", "Procurement, Tender & Budget Violations", 15),
                ("other", "Boshqa tizimli murojaatlar", "Другие системные сигналы", "Other Systemic Reports", 15),
            ],
            "news": (
                "O‘zbekiston Respublikasi miqyosida Multi-Tenant komplayens ekotizimi (Sinov)",
                "Республиканская Multi-Tenant экосистема антикоррупционного комплаенса (Тест)",
                "Republic-Wide Multi-Tenant Anti-Corruption Compliance Ecosystem (Test)",
                "Har bir vazirlik, hokimlik va OTM o‘zining kriptografik ajratilgan (Zero-Trust) bazasi va SHA-256 audit zanjiriga ega bo‘lgan holda yagona milliy standartda ishlaydi.",
                "Каждое ведомство, хокимият и вуз Республики получает криптографически изолированный контур (Zero-Trust) и собственную цепочку SHA-256 аудита в рамках единого национального стандарта.",
                "Every ministry, regional authority, and university operates inside its own cryptographically isolated Zero-Trust tenant with an independent SHA-256 audit chain.",
            ),
            "risk_proc": "Davlat xaridlari va idoralararo subsidiyalarni taqsimlashda affillanganlik xavfi (Demo)",
            "plan_title": "O‘zbekiston Respublikasi 2026–2027 raqamli komplayens yo‘l xaritasi (Demo)",
            "report_title": (
                "Respublika tarmog‘i yig‘ma ochiq hisoboti — 2026-Q4 (Sintetik)",
                "Сводный республиканский отчёт открытости — 2026-Q4 (Синтетический)",
                "Republic Network Consolidated Transparency Report — Q4 2026 (Synthetic)",
            ),
            "report_stats": {"total_received": 148, "closed": 121, "in_progress": 27, "note": "SYNTHETIC_DEV_DATA"},
        },
    ]

    for spec in tenants_spec:
        if db.query(Organization).filter(Organization.slug == spec["slug"]).first():
            continue

        t_org = Organization(
            slug=spec["slug"],
            name_uz=spec["name_uz"],
            name_ru=spec["name_ru"],
            name_en=spec["name_en"],
        )
        db.add(t_org)
        db.flush()

        first_dept_id = None
        for idx, (code, uz, ru, en) in enumerate(spec["depts"]):
            d = Department(organization_id=t_org.id, code=code, name_uz=uz, name_ru=ru, name_en=en)
            db.add(d)
            db.flush()
            if idx == 0:
                first_dept_id = d.id

        for code, uz, ru, en, sla in spec["cats"]:
            db.add(ComplaintCategory(organization_id=t_org.id, code=code, name_uz=uz, name_ru=ru, name_en=en, default_sla_days=sla))

        officer = User(
            organization_id=t_org.id,
            department_id=first_dept_id,
            email=spec["officer_email"],
            password_hash=hash_password("UnitOfficer123!"),
            full_name=spec["officer_name"],
            mfa_enabled=True,
            mfa_secret_enc=encrypt_field(DEV_TOTP_SECRET),
        )
        db.add(officer)
        db.flush()
        db.add(UserRole(user_id=officer.id, role_id=unit_role.id))

        db.add(SystemSetting(
            organization_id=t_org.id,
            key="legal_notice_draft",
            value_json={
                "approved": False,
                "uz": "[LEGAL REVIEW PENDING — DRAFT NOTICE] Murojaat O‘zR qonunchiligi asosida ko‘rib chiqiladi; atayin yolg‘on ma’lumot berish javobgarlikka sabab bo‘ladi.",
                "ru": "[LEGAL REVIEW PENDING — DRAFT NOTICE] Обращение рассматривается в соответствии с законодательством РУз; заведомо ложный донос влечёт ответственность.",
                "en": "[LEGAL REVIEW PENDING — DRAFT NOTICE] Processed under Republic of Uzbekistan law; knowingly false allegations are prohibited.",
            },
        ))

        t_uz, t_ru, t_en, b_uz, b_ru, b_en = spec["news"]
        db.add(PublicContent(
            organization_id=t_org.id,
            content_type="news",
            title_uz=t_uz,
            title_ru=t_ru,
            title_en=t_en,
            body_uz=b_uz,
            body_ru=b_ru,
            body_en=b_en,
        ))

        rk = RiskRegister(
            organization_id=t_org.id,
            department_id=first_dept_id,
            process_name=spec["risk_proc"],
            risk_category="Davlat boshqaruvi va xaridlar",
            description="Inson omili va affillangan shaxslar ishtirokidagi jarayonlarda korrupsiyaviy xavf (sintetik namuna).",
            root_cause="Avtomatlashtirilgan manfaatlar to‘qnashuvi filtri yo‘qligi.",
            potential_impact="Byudjet mablag‘lari samaradorligi va jamoatchilik ishonchining pasayishi.",
            owner_user_id=officer.id,
        )
        db.add(rk)
        db.flush()
        db.add(RiskAssessment(
            risk_id=rk.id,
            assessment_type="inherent",
            probability_score=4,
            impact_score=5,
            total_score=20,
            overall_level="high",
            methodology_version="DEV_DEFAULT_v1",
            rationale="4 x 5 = 20 (High 13-25)",
            assessed_by_user_id=officer.id,
        ))

        pl = ActionPlan(organization_id=t_org.id, title=spec["plan_title"], period_label="2026–2027")
        db.add(pl)
        db.flush()
        db.add(PreventiveMeasure(
            action_plan_id=pl.id,
            risk_id=rk.id,
            title="Raqamli deklaratsiya va avtomatik COI tekshiruvini joriy etish (Demo)",
            owner_user_id=officer.id,
            due_at=utc_now() + timedelta(days=45),
            status="in_progress",
            comment="Sintetik hududiy/respublika tadbiri.",
        ))

        rt_uz, rt_ru, rt_en = spec["report_title"]
        db.add(PublicReport(
            organization_id=t_org.id,
            period_label="2026-Q4 (Demo)",
            title_uz=rt_uz,
            title_ru=rt_ru,
            title_en=rt_en,
            summary_json=spec["report_stats"],
        ))
    db.commit()


def seed_initial_data(db: Session) -> Organization:
    org = db.query(Organization).filter(Organization.slug == "buxdu").first()
    if org:
        _ensure_federation_tenants(db)
        return org

    org = Organization(
        slug="buxdu",
        name_uz="Buxoro davlat universiteti (BuxDU)",
        name_ru="Бухарский государственный университет (БухГУ)",
        name_en="Bukhara State University (BuxDU)",
    )
    db.add(org)
    db.flush()

    # Permissions
    perm_map: dict[str, Permission] = {}
    for code, desc in PERMISSIONS:
        p = Permission(code=code, description=desc)
        db.add(p)
        perm_map[code] = p
    db.flush()

    # Roles & RolePermissions
    role_map: dict[str, Role] = {}
    for code, (uz, ru, en, req_mfa, perm_codes) in ROLE_MATRIX.items():
        r = Role(code=code, name_uz=uz, name_ru=ru, name_en=en, requires_mfa=req_mfa)
        db.add(r)
        db.flush()
        role_map[code] = r
        for pc in perm_codes:
            db.add(RolePermission(role_id=r.id, permission_id=perm_map[pc].id))

    # Synthetic Dev Departments (explicitly non-official dev fixtures per L5)
    depts_data = [
        ("IT_FAC", "Axborot texnologiyalari fakulteti (Demo)", "Факультет информационных технологий (Демо)", "Faculty of Information Technology (Demo)"),
        ("ECON_FAC", "Iqtisodiyot va turizm fakulteti (Demo)", "Факультет экономики и туризма (Демо)", "Faculty of Economics & Tourism (Demo)"),
        ("HIST_LAW", "Tarix va yuridik fakulteti (Demo)", "Факультет истории и права (Демо)", "Faculty of History & Law (Demo)"),
        ("PHIL_FAC", "Filologiya fakulteti (Demo)", "Филологический факультет (Демо)", "Faculty of Philology (Demo)"),
        ("ACU_UNIT", "Korrupsiyaga qarshi kurashish bo‘limi", "Антикоррупционное подразделение", "Anti-Corruption Compliance Unit"),
    ]
    dept_map: dict[str, Department] = {}
    for code, uz, ru, en in depts_data:
        d = Department(organization_id=org.id, code=code, name_uz=uz, name_ru=ru, name_en=en)
        db.add(d)
        dept_map[code] = d
    db.flush()

    # 5 Starter Dev Categories (4 core + Other / Boshqa)
    cats_data = [
        ("bribery_extortion", "Pora / ta‘magirlik", "Взятка / вымогательство", "Bribery / Extortion", 15),
        ("pressure_retaliation", "Bosim / xabar uchun ta‘qib", "Давление / преследование за сообщение", "Pressure / Retaliation", 10),
        ("unfair_assessment_coi", "Adolatsiz baholash / manfaatlar to‘qnashuvi", "Несправедливое оценивание / конфликт интересов", "Unfair Assessment / Conflict of Interest", 15),
        ("unauthorized_collections", "Noqonuniy pul yig‘imlari", "Несанкционированные сборы", "Unauthorized Collections", 15),
        ("other", "Boshqa", "Другое", "Other", 15),
    ]
    for code, uz, ru, en, sla in cats_data:
        db.add(ComplaintCategory(organization_id=org.id, code=code, name_uz=uz, name_ru=ru, name_en=en, default_sla_days=sla))

    # Synthetic Dev Users (distinct accounts per role; privileged roles have MFA enabled)
    dev_users = [
        ("student@demo.buxdu.uz", "StudentPass123!", "Talaba Namuna", "student", "IT_FAC", False),
        ("staff@demo.buxdu.uz", "StaffPass123!", "Xodim Namuna", "employee", "ECON_FAC", False),
        ("caseworker@demo.buxdu.uz", "Caseworker123!", "Ijrochi Namuna", "caseworker", "ACU_UNIT", False),
        ("unit@demo.buxdu.uz", "UnitOfficer123!", "KQKBB Mutaxassisi", "anticorruption_unit", "ACU_UNIT", True),
        ("rector@demo.buxdu.uz", "Management123!", "Rahbariyat Vakili", "management", None, True),
        ("admin@demo.buxdu.uz", "SysAdmin123!", "Tizim Administratori", "admin", None, True),
        ("auditor@demo.buxdu.uz", "SysAuditor123!", "Tizim Auditori", "auditor", None, True),
    ]
    user_map: dict[str, User] = {}
    for email, pw, name, rcode, dcode, mfa in dev_users:
        u = User(
            organization_id=org.id,
            department_id=dept_map[dcode].id if dcode else None,
            email=email,
            password_hash=hash_password(pw),
            full_name=name,
            mfa_enabled=mfa,
            mfa_secret_enc=encrypt_field(DEV_TOTP_SECRET) if mfa else None,
        )
        db.add(u)
        db.flush()
        db.add(UserRole(user_id=u.id, role_id=role_map[rcode].id))
        user_map[rcode] = u

    # Editable System Settings (DEV_DEFAULT & DRAFT legal notices per L2/L3/L7/L8)
    settings_data = [
        ("sla_config", {"triage_business_days": 2, "investigation_calendar_days": 15, "warning_pct": 80, "escalation_pct": 100, "tag": "DEV_DEFAULT"}),
        ("risk_methodology", {"version": "DEV_DEFAULT_v1", "low": [1, 5], "medium": [6, 12], "high": [13, 25], "tag": "DEV_DEFAULT"}),
        ("public_stats_policy", {"min_k_threshold": 5, "publish_departments": False, "tag": "DEV_DEFAULT"}),
        ("legal_notice_draft", {
            "approved": False,
            "uz": "[LEGAL REVIEW PENDING — DRAFT NOTICE] Ushbu murojaatni yuborish orqali siz ma‘lumotlarni qayta ishlash qoidalari bilan tanishganingizni va atayin yolg‘on ma‘lumot bermaslik majburiyatini tasdiqlaysiz. Eslatma: tarmoq infratuzilmasi va fayl metama‘lumotlari texnik cheklovlarga ega bo‘lishi mumkin.",
            "ru": "[LEGAL REVIEW PENDING — DRAFT NOTICE] Отправляя обращение, вы подтверждаете ознакомление с правилами обработки данных и предупреждением об ответственности за заведомо ложные сведения. Техническая анонимность зависит от инфраструктуры и метаданных вложений.",
            "en": "[LEGAL REVIEW PENDING — DRAFT NOTICE] By submitting this report, you acknowledge the data processing rules and the legal warning regarding knowingly false allegations. Technical anonymity may be affected by network infrastructure or attachment metadata.",
        }),
    ]
    for k, v in settings_data:
        db.add(SystemSetting(organization_id=org.id, key=k, value_json=v))

    # Public Portal Content (Trilingual)
    db.add(PublicContent(
        organization_id=org.id,
        content_type="news",
        title_uz="BuxDUda raqamli antikorrupsiya boshqaruvi (UACP) sinov bosqichida",
        title_ru="Цифровая антикоррупционная платформа UACP БухГУ на этапе тестирования",
        title_en="BuxDU Digital Anti-Corruption Platform (UACP) in Pilot Preparation",
        body_uz="UACP platformasi murojaatlarni xavfsiz qabul qilish, korrupsion xavflarni baholash va ochiq statistikani yuritish uchun ishlab chiqilmoqda (sintetik sinov rejimi).",
        body_ru="Платформа UACP разрабатывается для безопасного приёма обращений, управления коррупционными рисками и публикации обезличенной статистики (режим синтетического тестирования).",
        body_en="The UACP platform is being developed for secure complaint intake, corruption risk management, and anonymized public transparency reporting (synthetic test mode).",
    ))
    db.add(PublicContent(
        organization_id=org.id,
        content_type="faq",
        title_uz="Anonim va identifikatsiyalangan murojaat o‘rtasida qanday farq bor?",
        title_ru="В чём разница между анонимным и идентифицированным обращением?",
        title_en="What is the difference between anonymous and identified reports?",
        body_uz="Anonim murojaatda ro‘yxatdan o‘tish, telefon yoki email talab qilinmaydi; sizga bir martalik maxfiy kod beriladi. Identifikatsiyalangan murojaatda esa shaxsiy kabinet orqali javoblar olasiz va shaxsingiz alohida himoyalangan omborda saqlanadi.",
        body_ru="Анонимное обращение не требует аккаунта, телефона или email; вы получаете одноразовый секретный код. Идентифицированное обращение подаётся через личный кабинет, а ваши данные хранятся отдельно от текста дела.",
        body_en="Anonymous reports require no account, phone, or email and issue a one-time tracking secret. Identified reports are managed in your cabinet with identity data stored separately from case content.",
    ))

    # Sample Synthetic Risk & Action Plan (clearly labeled DEV_DEFAULT)
    risk = RiskRegister(
        organization_id=org.id,
        department_id=dept_map["ECON_FAC"].id,
        process_name="Yakuniy nazorat va qayta topshirish jarayoni (Demo)",
        risk_category="Baholash jarayoni",
        description="Imtihon qaydnomasini yopishdan keyingi tahrirlash va qayta topshirishda manfaatlar to‘qnashuvi xavfi (sintetik namuna).",
        root_cause="Qo‘lda nazorat va ikki bosqichli tasdiqlash yetishmasligi.",
        potential_impact="Baholash adolatliligiga ishonch pasayishi.",
        owner_user_id=user_map["anticorruption_unit"].id,
    )
    db.add(risk)
    db.flush()
    db.add(RiskAssessment(
        risk_id=risk.id,
        assessment_type="inherent",
        probability_score=4,
        impact_score=4,
        total_score=16,
        overall_level="high",
        methodology_version="DEV_DEFAULT_v1",
        rationale="Sintetik boshlang‘ich baholash (4 x 4 = 16 -> High 13-25).",
        assessed_by_user_id=user_map["anticorruption_unit"].id,
    ))

    plan = ActionPlan(organization_id=org.id, title="2026-2027 Profilaktika Rejasi (Demo)", period_label="2026 Q4 - 2027 Q2")
    db.add(plan)
    db.flush()
    db.add(PreventiveMeasure(
        action_plan_id=plan.id,
        risk_id=risk.id,
        title="Barcha fakultetlarda manfaatlar to‘qnashuvi bo‘yicha seminar o‘tkazish (Demo)",
        owner_user_id=user_map["anticorruption_unit"].id,
        due_at=utc_now() + timedelta(days=30),
        status="in_progress",
        comment="Sintetik demo tadbir.",
    ))

    db.add(PublicReport(
        organization_id=org.id,
        period_label="2026-Q4 (Demo)",
        title_uz="2026-yil 4-chorak ochiq hisobot (Sintetik namuna)",
        title_ru="Публичный отчёт за 4-й квартал 2026 г. (Синтетический пример)",
        title_en="Q4 2026 Public Transparency Report (Synthetic Sample)",
        summary_json={"total_received": 12, "closed": 9, "in_progress": 3, "note": "SYNTHETIC_DEV_DATA"},
    ))

    db.commit()
    _ensure_federation_tenants(db)
    return org
