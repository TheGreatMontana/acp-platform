import React, { useEffect, useState } from 'react';
import {
  Search,
  AlertTriangle,
  CheckCircle2,
  Copy,
  Lock,
  Upload,
  Sparkles,
  ArrowRight,
  EyeOff,
  FileCheck2,
  UserCheck,
  ChevronDown,
} from 'lucide-react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { api, type PortalMeta, type UserProfile } from '../api/client';
import { type Locale, pickLocalized, tStatus, UI_TEXT } from '../i18n/translations';
import { CompletenessRing } from './ArtShapes';

export type PublicTab = 'home' | 'submit' | 'track' | 'stats' | 'info';

interface Props {
  meta: PortalMeta;
  tab: PublicTab;
  onChangeTab: (tab: PublicTab) => void;
  orgSlug: string;
  onSelectOrgSlug: (slug: string) => void;
  locale: Locale;
  user: UserProfile | null;
  onOpenLogin: () => void;
  onOpenWorkspace: () => void;
}

export default function PublicPortal({
  meta,
  tab,
  onChangeTab: setTab,
  orgSlug,
  onSelectOrgSlug,
  locale,
  user,
  onOpenLogin,
  onOpenWorkspace,
}: Props) {
  const t = UI_TEXT[locale];
  const [content, setContent] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [reports, setReports] = useState<any[]>([]);
  const [network, setNetwork] = useState<any>(null);

  // Intake form
  const [mode, setMode] = useState<'anonymous' | 'identified'>('anonymous');
  const [categoryId, setCategoryId] = useState(meta.categories[0]?.id || '');
  const [deptId, setDeptId] = useState('');
  const [description, setDescription] = useState('');
  const [period, setPeriod] = useState('');
  const [evidenceFile, setEvidenceFile] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [advisory, setAdvisory] = useState<{
    completeness_score: number;
    missing_elements: string[];
    urgency_signal: string;
    suggested_category_code: string | null;
  } | null>(null);
  const [oneTimeReceipt, setOneTimeReceipt] = useState<{
    public_number: string;
    tracking_secret?: string;
    exif_stripped?: boolean;
  } | null>(null);
  const [copied, setCopied] = useState(false);

  // Tracker
  const [trackNum, setTrackNum] = useState('');
  const [trackSecret, setTrackSecret] = useState('');
  const [trackResult, setTrackResult] = useState<any>(null);
  const [trackError, setTrackError] = useState('');
  const [trackReply, setTrackReply] = useState('');

  useEffect(() => {
    setCategoryId(meta.categories[0]?.id || '');
    setDeptId('');
  }, [meta.organization.id]);

  useEffect(() => {
    api.getPublicContent(orgSlug).then(setContent).catch(() => {});
    api.getPublicStats(orgSlug).then(setStats).catch(() => {});
    api.getPublicReports(orgSlug).then(setReports).catch(() => {});
    api.getNetworkOverview().then(setNetwork).catch(() => {});
  }, [orgSlug]);

  useEffect(() => {
    if (description.trim().length < 15) {
      setAdvisory(null);
      return;
    }
    const selectedCat = meta.categories.find((c) => c.id === categoryId);
    const timer = setTimeout(() => {
      api
        .previewIntakeAdvisory({
          category_code: selectedCat?.code || 'other',
          has_department: Boolean(deptId),
          has_period: Boolean(period.trim()),
          has_attachment: Boolean(evidenceFile),
          description,
        })
        .then(setAdvisory)
        .catch(() => {});
    }, 350);
    return () => clearTimeout(timer);
  }, [description, categoryId, deptId, period, evidenceFile]);

  const legalText =
    (locale === 'ru' ? meta.legal_notice.ru : locale === 'en' ? meta.legal_notice.en : meta.legal_notice.uz) ||
    '[LEGAL REVIEW PENDING — DRAFT NOTICE]';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitError('');
    if (!consent) {
      setSubmitError(
        locale === 'ru'
          ? 'Подтвердите ознакомление с правилами перед отправкой.'
          : locale === 'en'
          ? 'Please acknowledge the rules before submitting.'
          : 'Yuborishdan oldin qoidalar bilan tanishganingizni tasdiqlang.'
      );
      return;
    }
    setSubmitting(true);
    try {
      const payload = {
        organization_slug: orgSlug,
        category_id: categoryId,
        department_id: deptId || null,
        description,
        event_period_text: period || null,
        consent_acknowledged: true,
      };
      let exifStripped = false;
      if (mode === 'identified') {
        const res = await api.submitIdentified({ ...payload, preferred_channel: 'in_app' });
        if (evidenceFile) {
          const att = await api.uploadMyComplaintAttachment(res.complaint_id, evidenceFile);
          exifStripped = att.exif_metadata_stripped;
        }
        setOneTimeReceipt({ public_number: res.public_number, exif_stripped: exifStripped });
      } else {
        const res = await api.submitAnonymous(payload);
        if (evidenceFile) {
          const att = await api.uploadAnonymousAttachment(res.public_number, res.tracking_secret, evidenceFile);
          exifStripped = att.exif_metadata_stripped;
        }
        setOneTimeReceipt({
          public_number: res.public_number,
          tracking_secret: res.tracking_secret,
          exif_stripped: exifStripped,
        });
      }
      setDescription('');
      setPeriod('');
      setEvidenceFile(null);
      setConsent(false);
      setAdvisory(null);
      api.getPublicStats(orgSlug).then(setStats).catch(() => {});
    } catch (err: any) {
      setSubmitError(err.message || 'Submission failed');
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerifyTrack = async (e: React.FormEvent) => {
    e.preventDefault();
    setTrackError('');
    setTrackResult(null);
    try {
      const res = await api.verifyTracking(trackNum, trackSecret);
      setTrackResult(res);
    } catch (err: any) {
      setTrackError(err.message || 'Verification failed');
    }
  };

  const handleTrackReply = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!trackReply.trim()) return;
    try {
      await api.sendAnonymousReply(trackNum, trackSecret, trackReply);
      setTrackReply('');
      setTrackResult(await api.verifyTracking(trackNum, trackSecret));
    } catch (err: any) {
      setTrackError(err.message);
    }
  };

  const suggestedCatObj = advisory?.suggested_category_code
    ? meta.categories.find((c) => c.code === advisory.suggested_category_code)
    : null;

  const guarantees = [
    {
      icon: EyeOff,
      title: locale === 'ru' ? 'Анонимно' : locale === 'en' ? 'Anonymous' : 'Anonim',
      desc:
        locale === 'ru'
          ? 'Без регистрации, телефона и личных данных.'
          : locale === 'en'
          ? 'No account, phone, or personal details required.'
          : 'Ro‘yxatdan o‘tish va shaxsiy ma’lumotlarsiz.',
    },
    {
      icon: Lock,
      title: locale === 'ru' ? 'Защищено' : locale === 'en' ? 'Protected' : 'Himoyalangan',
      desc:
        locale === 'ru'
          ? 'Текст шифруется, метаданные фото очищаются.'
          : locale === 'en'
          ? 'Reports are encrypted and photo metadata removed.'
          : 'Matn shifrlanadi, rasm metama’lumotlari tozalanadi.',
    },
    {
      icon: FileCheck2,
      title: locale === 'ru' ? 'Прозрачно' : locale === 'en' ? 'Trackable' : 'Shaffof',
      desc:
        locale === 'ru'
          ? 'Проверка статуса и ответы по секретному коду.'
          : locale === 'en'
          ? 'Track verification status with a private code.'
          : 'Maxfiy kod orqali holat va javoblarni ko‘ring.',
    },
  ];

  const steps = [
    {
      n: '1',
      title: locale === 'ru' ? 'Опишите ситуацию' : locale === 'en' ? 'Describe the issue' : 'Holatni yozing',
      desc:
        locale === 'ru'
          ? 'Выберите организацию, категорию и при желании прикрепите файл.'
          : locale === 'en'
          ? 'Choose the institution, category, and attach optional evidence.'
          : 'Tashkilot va toifani tanlang, xohlasangiz dalil biriktiring.',
    },
    {
      n: '2',
      title: locale === 'ru' ? 'Сохраните код' : locale === 'en' ? 'Save your code' : 'Kodni saqlang',
      desc:
        locale === 'ru'
          ? 'После отправки система выдаст номер дела и одноразовый секретный ключ.'
          : locale === 'en'
          ? 'You will receive a case number and a one-time tracking key.'
          : 'Yuborilgach, murojaat raqami va bir martalik maxfiy kod beriladi.',
    },
    {
      n: '3',
      title: locale === 'ru' ? 'Следите за проверкой' : locale === 'en' ? 'Follow progress' : 'Natijani kuzating',
      desc:
        locale === 'ru'
          ? 'Проверяйте статус и отвечайте проверяющему без раскрытия личности.'
          : locale === 'en'
          ? 'Check status updates and reply without revealing your identity.'
          : 'Shaxsingizni ochmasdan javoblarni oling va holatni kuzating.',
    },
  ];

  return (
    <div className={`w-full max-w-[1480px] mx-auto px-4 sm:px-6 lg:px-10 ${tab === 'home' ? 'flex-1 flex flex-col justify-center py-5 sm:py-8 lg:py-10' : 'py-4 sm:py-7'}`}>
      {/* ==================== HOME ==================== */}
      {tab === 'home' && (
        <div className="space-y-6 sm:space-y-8 lg:space-y-10 animate-reveal">
          <section className="py-1 sm:py-2">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 lg:gap-12 items-center">
              {/* Mobile-first clean visual banner on top, right column on desktop */}
              <div className="order-first lg:order-last lg:col-span-5">
                <div className="rounded-2xl sm:rounded-3xl overflow-hidden border border-[#E3DDD1] shadow-md sm:shadow-lg bg-[#081A33]">
                  <img
                    src="/art/acp-hero-universal.jpg"
                    alt="Modern Civic & Institutional Transparency Plaza"
                    className="w-full h-[185px] sm:h-[330px] lg:h-[410px] object-cover"
                  />
                </div>
              </div>

              <div className="lg:col-span-7 space-y-4 sm:space-y-5">
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white border border-[#E3DDD1] text-xs font-semibold text-[#081A33]">
                  <span className="w-2 h-2 rounded-full bg-[#0B7A75]" />
                  <span>{t.brandSub}</span>
                </div>

                <h1 className="text-[28px] sm:text-4xl lg:text-[2.85rem] font-extrabold text-[#081A33] tracking-tight leading-[1.12] lg:min-h-[2.3em]">
                  {t.heroTitle}
                </h1>

                <p className="text-[15px] sm:text-base lg:text-lg text-slate-600 leading-relaxed max-w-3xl lg:min-h-[3.2em]">
                  {t.heroSub}
                </p>

                {/* Full-width thumb-friendly buttons on mobile, fixed min-width on desktop */}
                <div className="flex flex-col sm:flex-row sm:items-center gap-3">
                  <button
                    onClick={() => setTab('submit')}
                    className="w-full sm:w-auto sm:min-w-[210px] inline-flex items-center justify-center gap-2.5 px-6 py-3 rounded-xl bg-[#081A33] hover:bg-[#102A4C] text-white text-sm sm:text-base font-bold transition shadow-sm cursor-pointer"
                  >
                    <span>{t.ctaSubmit}</span>
                    <ArrowRight className="w-4 h-4 text-[#5EEAD4] shrink-0" />
                  </button>

                  <button
                    onClick={() => setTab('track')}
                    className="w-full sm:w-auto sm:min-w-[210px] inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-white hover:bg-[#EAE3D2] text-[#081A33] border border-[#D8CFC0] text-sm sm:text-base font-bold transition cursor-pointer"
                  >
                    <Search className="w-4 h-4 text-[#0B7A75] shrink-0" />
                    <span>{t.ctaTrack}</span>
                  </button>
                </div>

                {/* Clean tactile guarantee tiles on mobile, left-aligned 3-column strip on desktop */}
                <div className="pt-4 border-t border-[#E3DDD1] grid grid-cols-1 sm:grid-cols-3 gap-3 sm:gap-5">
                  {guarantees.map((g) => {
                    const GIcon = g.icon;
                    return (
                      <div
                        key={g.title}
                        className="flex sm:block items-start gap-3 p-3.5 sm:p-0 rounded-2xl sm:rounded-none bg-white sm:bg-transparent border border-[#E3DDD1] sm:border-0"
                      >
                        <div className="w-9 h-9 sm:w-auto sm:h-auto rounded-xl bg-[#0B7A75]/10 sm:bg-transparent flex items-center justify-center sm:justify-start shrink-0 sm:mb-1">
                          <GIcon className="w-4 h-4 text-[#0B7A75]" />
                        </div>
                        <div>
                          <div className="text-sm font-bold text-[#081A33]">{g.title}</div>
                          <p className="text-xs sm:text-sm text-slate-600 mt-0.5 leading-snug">{g.desc}</p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          </section>

          {/* 3 Simple Steps — Visible Above the Fold on Desktop */}
          <section className="grid grid-cols-1 md:grid-cols-3 gap-3.5 sm:gap-5">
            {steps.map((s) => (
              <div key={s.n} className="paper-card rounded-2xl p-4 sm:p-5 flex items-start gap-3.5">
                <div className="w-8 h-8 rounded-xl bg-[#081A33] text-white font-bold text-sm flex items-center justify-center shrink-0">
                  {s.n}
                </div>
                <div>
                  <h2 className="text-sm sm:text-base font-bold text-[#081A33]">{s.title}</h2>
                  <p className="text-xs sm:text-sm text-slate-600 mt-1 leading-snug">{s.desc}</p>
                </div>
              </div>
            ))}
          </section>
        </div>
      )}

      {/* ==================== SUBMIT (CLEAN STRUCTURED 2-COLUMN STUDIO) ==================== */}
      {tab === 'submit' && (
        <div className="animate-reveal">
          {oneTimeReceipt ? (
            <div className="max-w-3xl mx-auto paper-card rounded-3xl p-8 border-2 border-[#0B7A75] space-y-5">
              <div className="flex items-center gap-3 text-[#0B7A75]">
                <CheckCircle2 className="w-7 h-7 shrink-0" />
                <h2 className="font-extrabold text-xl text-[#081A33]">
                  {oneTimeReceipt.tracking_secret
                    ? t.oneTimeTitle
                    : locale === 'ru'
                    ? 'Обращение зарегистрировано'
                    : locale === 'en'
                    ? 'Report registered'
                    : 'Murojaat qabul qilindi'}
                </h2>
              </div>

              {oneTimeReceipt.tracking_secret && (
                <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-sm text-amber-950">
                  {t.oneTimeWarn}
                </div>
              )}

              {oneTimeReceipt.exif_stripped && (
                <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-sm text-emerald-900">
                  ✓{' '}
                  {locale === 'ru'
                    ? 'Метаданные изображения очищены.'
                    : locale === 'en'
                    ? 'Image metadata removed.'
                    : 'Rasm metama’lumotlari tozalandi.'}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 bg-[#F9F7F2] p-5 rounded-2xl border border-[#E3DDD1] font-mono">
                <div>
                  <span className="text-xs text-slate-500 block mb-1">{t.caseNumber}</span>
                  <span className="text-lg font-bold text-[#081A33]">{oneTimeReceipt.public_number}</span>
                </div>
                {oneTimeReceipt.tracking_secret && (
                  <div>
                    <span className="text-xs text-slate-500 block mb-1">{t.trackingSecret}</span>
                    <span className="text-base font-bold text-rose-700 break-all">{oneTimeReceipt.tracking_secret}</span>
                  </div>
                )}
              </div>

              <div className="flex flex-wrap gap-3">
                {oneTimeReceipt.tracking_secret && (
                  <button
                    onClick={() => {
                      navigator.clipboard?.writeText(`${oneTimeReceipt.public_number} | ${oneTimeReceipt.tracking_secret}`);
                      setCopied(true);
                    }}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#081A33] text-white text-sm font-bold cursor-pointer"
                  >
                    <Copy className="w-4 h-4" /> {copied ? t.copied : t.copyCredentials}
                  </button>
                )}
                <button
                  onClick={() => {
                    if (oneTimeReceipt.tracking_secret) {
                      setTrackNum(oneTimeReceipt.public_number);
                      setTrackSecret(oneTimeReceipt.tracking_secret);
                      setTab('track');
                    } else if (user) {
                      onOpenWorkspace();
                    }
                    setOneTimeReceipt(null);
                  }}
                  className="px-5 py-2.5 rounded-xl bg-[#F5F2EB] border border-[#D8CFC0] text-[#081A33] text-sm font-bold cursor-pointer"
                >
                  {t.savedContinue}
                </button>
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl sm:text-3xl font-extrabold text-[#081A33] tracking-tight">{t.navSubmit}</h2>
                <p className="text-sm text-slate-600 mt-1">
                  {locale === 'ru'
                    ? 'Выберите формат и категорию — отправка занимает меньше минуты.'
                    : locale === 'en'
                    ? 'Choose your privacy mode and category — takes under a minute.'
                    : 'Format va toifani tanlang — yuborish bir daqiqadan kam vaqt oladi.'}
                </p>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-12 gap-7 items-start">
                {/* Left 8 cols: Modern Visual Selector Form */}
                <form onSubmit={handleSubmit} className="lg:col-span-8 paper-card rounded-3xl p-5 sm:p-8 space-y-7">
                  {/* STEP 1: Mode Selection Cards */}
                  <div className="space-y-2.5">
                    <label className="block text-sm font-bold text-[#081A33]">
                      1. {locale === 'ru' ? 'Формат обращения' : locale === 'en' ? 'Submission Mode' : 'Murojaat formati'}
                    </label>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <button
                        type="button"
                        onClick={() => setMode('anonymous')}
                        className={`p-4 rounded-2xl border-2 text-left transition flex items-start gap-3.5 cursor-pointer ${
                          mode === 'anonymous'
                            ? 'border-[#081A33] bg-[#081A33]/[0.03] shadow-xs'
                            : 'border-[#E3DDD1] bg-[#FCFBF8] hover:border-[#C7BFA9]'
                        }`}
                      >
                        <div
                          className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${
                            mode === 'anonymous' ? 'bg-[#081A33] text-[#5EEAD4]' : 'bg-[#F5F2EB] text-[#0B7A75]'
                          }`}
                        >
                          <EyeOff className="w-5 h-5" />
                        </div>
                        <div>
                          <div className="font-bold text-sm text-[#081A33]">{t.modeAnonymous}</div>
                          <div className="text-xs text-slate-500 mt-0.5 leading-snug">
                            {locale === 'ru'
                              ? 'Без входа и личных данных. Выдаётся секретный код.'
                              : locale === 'en'
                              ? 'No login or personal data. One-time secret code.'
                              : 'Kirishsiz va shaxsiy ma’lumotsiz. Maxfiy kod beriladi.'}
                          </div>
                        </div>
                      </button>

                      <button
                        type="button"
                        onClick={() => {
                          if (!user) {
                            onOpenLogin();
                          } else {
                            setMode('identified');
                            const myOrg = (meta.organizations || []).find((o) => o.id === user.organization_id);
                            if (myOrg && myOrg.slug !== orgSlug) onSelectOrgSlug(myOrg.slug);
                          }
                        }}
                        className={`p-4 rounded-2xl border-2 text-left transition flex items-start gap-3.5 cursor-pointer ${
                          mode === 'identified'
                            ? 'border-[#081A33] bg-[#081A33]/[0.03] shadow-xs'
                            : 'border-[#E3DDD1] bg-[#FCFBF8] hover:border-[#C7BFA9]'
                        }`}
                      >
                        <div
                          className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${
                            mode === 'identified' ? 'bg-[#081A33] text-[#5EEAD4]' : 'bg-[#F5F2EB] text-[#0B7A75]'
                          }`}
                        >
                          <UserCheck className="w-5 h-5" />
                        </div>
                        <div>
                          <div className="font-bold text-sm text-[#081A33]">
                            {t.modeIdentified} {!user && <span className="text-xs font-semibold text-[#0B7A75]">({t.signIn})</span>}
                          </div>
                          <div className="text-xs text-slate-500 mt-0.5 leading-snug">
                            {locale === 'ru'
                              ? 'Ответы и уведомления приходят в личный кабинет.'
                              : locale === 'en'
                              ? 'Official replies appear in your personal cabinet.'
                              : 'Javob va bildirishnomalar shaxsiy kabinetga keladi.'}
                          </div>
                        </div>
                      </button>
                    </div>
                  </div>

                  {/* STEP 2: Target Level Segmented Bar (Anonymous Mode) */}
                  {mode === 'anonymous' && (meta.organizations?.length || 0) > 1 && (
                    <div className="space-y-2.5">
                      <label className="block text-sm font-bold text-[#081A33]">
                        2. {locale === 'ru' ? 'Уровень / Организация' : locale === 'en' ? 'Target Level' : 'Tashkilot darajasi'}
                      </label>
                      <div className="grid grid-cols-3 gap-1.5 p-1.5 rounded-2xl bg-[#F5F2EB] border border-[#E3DDD1]">
                        {meta.organizations.map((o) => {
                          const active = o.slug === orgSlug;
                          const shortLabel =
                            o.slug === 'buxdu'
                              ? locale === 'ru' ? 'БухГУ' : 'BuxDU'
                              : o.slug === 'buxoro-viloyati'
                              ? locale === 'ru' ? 'Бухарская обл.' : locale === 'en' ? 'Bukhara Reg.' : 'Buxoro vil.'
                              : locale === 'ru' ? 'Республика' : locale === 'en' ? 'Republic' : 'Respublika';
                          return (
                            <button
                              key={o.slug}
                              type="button"
                              onClick={() => onSelectOrgSlug(o.slug)}
                              className={`py-2.5 px-2 rounded-xl text-xs sm:text-sm font-bold transition cursor-pointer ${
                                active
                                  ? 'bg-[#081A33] text-white shadow-xs'
                                  : 'text-slate-700 hover:bg-white/70 hover:text-[#081A33]'
                              }`}
                            >
                              {shortLabel}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* STEP 3: Interactive Clickable Category Chips (No Ugly Native Dropdown!) */}
                  <div className="space-y-2.5">
                    <label className="block text-sm font-bold text-[#081A33]">
                      {mode === 'anonymous' ? '3.' : '2.'} {t.categoryLabel}
                    </label>
                    <div className="flex flex-wrap gap-2">
                      {meta.categories.map((c) => {
                        const active = c.id === categoryId;
                        return (
                          <button
                            key={c.id}
                            type="button"
                            onClick={() => setCategoryId(c.id)}
                            className={`px-4 py-2.5 rounded-xl text-xs sm:text-sm font-semibold border transition cursor-pointer ${
                              active
                                ? 'bg-[#0B7A75] text-white border-[#0B7A75] shadow-xs'
                                : 'bg-[#FCFBF8] text-[#081A33] border-[#D8D0C0] hover:border-[#0B7A75] hover:bg-[#EEF8F7]/60'
                            }`}
                          >
                            {pickLocalized(c, locale)}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  {/* STEP 4: Department + Event Period */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-semibold text-slate-700 mb-1.5">{t.deptLabel}</label>
                      <div className="relative">
                        <select
                          value={deptId}
                          onChange={(e) => setDeptId(e.target.value)}
                          style={{ WebkitAppearance: 'none', MozAppearance: 'none', appearance: 'none' }}
                          className="w-full appearance-none rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] focus:bg-white focus:border-[#0B7A75] focus:outline-none pl-3.5 pr-10 py-2.5 text-sm text-[#081A33]"
                        >
                          <option value="">
                            {locale === 'ru' ? 'Не указано' : locale === 'en' ? 'Not specified' : 'Ko‘rsatilmagan'}
                          </option>
                          {meta.departments.map((d) => (
                            <option key={d.id} value={d.id}>
                              {pickLocalized(d, locale)}
                            </option>
                          ))}
                        </select>
                        <ChevronDown className="pointer-events-none w-4 h-4 text-slate-500 absolute right-3.5 top-1/2 -translate-y-1/2" />
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-semibold text-slate-700 mb-1.5">{t.periodLabel}</label>
                      <input
                        type="text"
                        value={period}
                        onChange={(e) => setPeriod(e.target.value)}
                        placeholder={locale === 'ru' ? 'Например: декабрь 2026' : locale === 'en' ? 'e.g., December 2026' : 'Masalan: 2026-yil dekabr'}
                        className="w-full rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] focus:bg-white focus:border-[#0B7A75] focus:outline-none px-3.5 py-2.5 text-sm"
                      />
                    </div>
                  </div>

                  {/* STEP 5: Description */}
                  <div>
                    <div className="flex items-center justify-between mb-1.5">
                      <label className="text-sm font-bold text-[#081A33]">{t.descLabel}</label>
                      <span className="text-xs font-mono text-slate-400">{description.trim().length} / 6000</span>
                    </div>
                    <textarea
                      rows={5}
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      placeholder={
                        locale === 'ru'
                          ? 'Опишите, что произошло, где и когда...'
                          : locale === 'en'
                          ? 'Describe what happened, where, and when...'
                          : 'Nima sodir bo‘lganini, qayerda va qachon bo‘lganini qisqacha yozing...'
                      }
                      minLength={15}
                      required
                      className="w-full rounded-2xl border border-[#D8D0C0] bg-[#FCFBF8] focus:bg-white focus:border-[#0B7A75] focus:outline-none px-4 py-3 text-sm leading-relaxed"
                    />
                  </div>

                  {suggestedCatObj && (
                    <div className="p-3.5 rounded-2xl bg-[#EEF8F7] border border-[#0B7A75]/25 flex flex-wrap items-center justify-between gap-3">
                      <div className="flex items-center gap-2 text-xs sm:text-sm text-[#081A33]">
                        <Sparkles className="w-4 h-4 text-[#0B7A75] shrink-0" />
                        <span>
                          {locale === 'ru' ? 'Похоже на категорию:' : locale === 'en' ? 'Matches category:' : 'Mos toifa:'}{' '}
                          <strong>{pickLocalized(suggestedCatObj, locale)}</strong>
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={() => setCategoryId(suggestedCatObj.id)}
                        className="px-3.5 py-1.5 rounded-lg bg-[#0B7A75] hover:bg-[#096561] text-white text-xs font-bold cursor-pointer"
                      >
                        {locale === 'ru' ? 'Выбрать' : locale === 'en' ? 'Switch' : 'Tanlash'}
                      </button>
                    </div>
                  )}

                  {/* File Attachment Row */}
                  <div className="p-4 rounded-2xl bg-[#F9F7F2] border border-[#E3DDD1] flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="text-sm font-semibold text-[#081A33]">
                        {locale === 'ru' ? 'Прикрепить доказательство (необязательно)' : locale === 'en' ? 'Attach file (optional)' : 'Dalil fayl biriktirish (ixtiyoriy)'}
                      </div>
                      <div className="text-xs text-slate-500 mt-0.5">
                        PDF, PNG, JPG, TXT • {locale === 'ru' ? 'Метаданные фото очищаются автоматически' : locale === 'en' ? 'Photo metadata stripped automatically' : 'Rasm metama’lumotlari avtomatik tozalanadi'}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <label className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-white border border-[#D8D0C0] text-sm font-semibold text-[#081A33] hover:bg-[#F5F2EB] transition cursor-pointer">
                        <Upload className="w-4 h-4 text-[#0B7A75]" />
                        <span className="max-w-[160px] truncate">
                          {evidenceFile ? evidenceFile.name : locale === 'ru' ? 'Выбрать файл' : locale === 'en' ? 'Choose file' : 'Fayl tanlash'}
                        </span>
                        <input
                          type="file"
                          accept=".pdf,.png,.jpg,.jpeg,.txt"
                          className="hidden"
                          onChange={(e) => setEvidenceFile(e.target.files?.[0] || null)}
                        />
                      </label>
                      {evidenceFile && (
                        <button
                          type="button"
                          onClick={() => setEvidenceFile(null)}
                          className="px-2.5 py-2 rounded-xl bg-white border border-[#D8D0C0] text-xs font-bold text-slate-500 hover:text-rose-700 cursor-pointer"
                        >
                          ×
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Honest Mode-Specific Consent + Submit */}
                  <div className="pt-2 border-t border-[#ECE7DC] space-y-4">
                    <label className="flex items-start gap-3 text-sm text-slate-700 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={consent}
                        onChange={(e) => setConsent(e.target.checked)}
                        className="mt-1 w-4 h-4 accent-[#081A33] shrink-0"
                      />
                      <span className="leading-snug">
                        {mode === 'anonymous'
                          ? locale === 'ru'
                            ? 'Подтверждаю, что передаю достоверные факты. Платформа не запрашивает и не сохраняет мои личные данные.'
                            : locale === 'en'
                            ? 'I confirm that the facts reported are accurate. This platform collects no personal data in anonymous mode.'
                            : 'Kiritilgan faktlar haqqoniy ekanini tasdiqlayman. Anonim rejimda shaxsiy ma’lumotlarim so‘ralmaydi va saqlanmaydi.'
                          : t.consentLabel}
                      </span>
                    </label>

                    {mode === 'identified' && (
                      <p className="text-xs text-slate-500 leading-relaxed bg-[#F9F7F2] rounded-xl p-3 border border-[#ECE7DC]">
                        {legalText}
                      </p>
                    )}

                    {submitError && (
                      <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-sm font-semibold text-rose-800">
                        {submitError}
                      </div>
                    )}

                    <button
                      type="submit"
                      disabled={submitting}
                      className="w-full py-3.5 rounded-xl bg-[#081A33] hover:bg-[#102A4C] disabled:opacity-50 text-white text-base font-bold transition shadow-sm cursor-pointer inline-flex items-center justify-center gap-2"
                    >
                      <Lock className="w-4 h-4 text-[#5EEAD4]" />
                      <span>{submitting ? '...' : t.submitBtn}</span>
                    </button>
                  </div>
                </form>

                {/* Right 4 cols: Sticky Protection & Live Checklist Sidebar */}
                <aside className="lg:col-span-4 lg:sticky lg:top-24 space-y-5">
                  <div className="paper-card rounded-3xl overflow-hidden">
                    <img
                      src="/art/acp-secure-submit.jpg"
                      alt="Protected Intake"
                      className="w-full h-48 object-cover border-b border-[#E3DDD1]"
                    />
                    <div className="p-6 space-y-4">
                      <div className="flex items-center gap-3.5 pb-4 border-b border-[#ECE7DC]">
                        <CompletenessRing
                          score={
                            advisory?.completeness_score ??
                            ((categoryId ? 20 : 0) +
                              (deptId ? 15 : 0) +
                              (period.trim() ? 15 : 0) +
                              (description.trim().length > 0 ? 15 : 0) +
                              (evidenceFile ? 15 : 0))
                          }
                          size={54}
                        />
                        <div>
                          <div className="text-sm font-bold text-[#081A33]">
                            {locale === 'ru' ? 'Готовность обращения' : locale === 'en' ? 'Report Readiness' : 'Murojaat tayyorligi'}
                          </div>
                          <p className="text-xs text-slate-500 mt-0.5">
                            {locale === 'ru' ? 'Чем точнее детали, тем быстрее проверка.' : locale === 'en' ? 'Clear details help speed up review.' : 'Aniq tafsilotlar tekshiruvni tezlashtiradi.'}
                          </p>
                        </div>
                      </div>

                      {/* Live Interactive Checklist */}
                      <div className="space-y-2 text-xs font-semibold">
                        {[
                          { ok: Boolean(categoryId), label: locale === 'ru' ? 'Категория выбрана' : locale === 'en' ? 'Category selected' : 'Toifa tanlandi' },
                          { ok: Boolean(deptId), label: locale === 'ru' ? 'Подразделение указано' : locale === 'en' ? 'Department specified' : 'Bo‘lim ko‘rsatildi' },
                          { ok: Boolean(period.trim()), label: locale === 'ru' ? 'Дата / период указаны' : locale === 'en' ? 'Date / period added' : 'Sana / davr kiritildi' },
                          { ok: description.trim().length >= 15, label: locale === 'ru' ? 'Описание ситуации (15+ симв.)' : locale === 'en' ? 'Description (15+ chars)' : 'Holat tavsifi (15+ belgi)' },
                          { ok: Boolean(evidenceFile), label: locale === 'ru' ? 'Файл-доказательство (опц.)' : locale === 'en' ? 'Attachment (optional)' : 'Dalil fayl (ixtiyoriy)' },
                        ].map((row) => (
                          <div key={row.label} className={`flex items-center gap-2 ${row.ok ? 'text-[#0B7A75]' : 'text-slate-400'}`}>
                            <CheckCircle2 className="w-4 h-4 shrink-0" />
                            <span>{row.label}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </aside>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ==================== TRACK ==================== */}
      {tab === 'track' && (
        <div className="max-w-5xl mx-auto space-y-6 animate-reveal">
          <form onSubmit={handleVerifyTrack} className="paper-card rounded-3xl p-6 sm:p-8 space-y-5">
            <h2 className="text-2xl font-extrabold text-[#081A33]">{t.navTrack}</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-1.5">{t.caseNumber}</label>
                <input
                  type="text"
                  value={trackNum}
                  onChange={(e) => setTrackNum(e.target.value)}
                  placeholder="UACP-2026-XXXXXXXX"
                  className="w-full rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3.5 py-2.5 text-sm font-mono"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-1.5">{t.trackingSecret}</label>
                <input
                  type="password"
                  value={trackSecret}
                  onChange={(e) => setTrackSecret(e.target.value)}
                  className="w-full rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3.5 py-2.5 text-sm font-mono"
                  required
                />
              </div>
            </div>
            {trackError && <div className="text-sm font-semibold text-rose-700">{trackError}</div>}
            <button
              type="submit"
              className="px-6 py-2.5 rounded-xl bg-[#081A33] hover:bg-[#102A4C] text-white text-sm font-bold cursor-pointer"
            >
              {t.verifyBtn}
            </button>
          </form>

          {trackResult && (
            <div className="paper-card rounded-3xl p-6 sm:p-8 space-y-5">
              <div className="flex items-center justify-between border-b border-[#ECE7DC] pb-4">
                <span className="font-mono text-lg font-extrabold text-[#081A33]">{trackResult.public_number}</span>
                <span className="px-3.5 py-1.5 rounded-full bg-[#0B7A75]/10 text-[#0B7A75] text-sm font-bold">
                  {tStatus(trackResult.status, locale)}
                </span>
              </div>

              {trackResult.attachments?.length > 0 && (
                <div className="text-sm text-slate-600">
                  <strong>{locale === 'ru' ? 'Файлы:' : locale === 'en' ? 'Files:' : 'Fayllar:'}</strong>{' '}
                  {trackResult.attachments.map((a: any) => a.filename).join(', ')}
                </div>
              )}

              <div className="space-y-3">
                <h3 className="text-sm font-bold text-[#081A33]">{t.messagesTitle}</h3>
                {trackResult.messages.length === 0 ? (
                  <p className="text-sm text-slate-500">{t.noMessages}</p>
                ) : (
                  trackResult.messages.map((m: any) => (
                    <div
                      key={m.id}
                      className={`p-4 rounded-2xl text-sm border ${
                        m.author_type === 'applicant'
                          ? 'bg-[#0B7A75]/8 border-[#0B7A75]/25 ml-6'
                          : 'bg-[#F9F7F2] border-[#E3DDD1] mr-6'
                      }`}
                    >
                      <div className="text-xs font-semibold text-slate-500 mb-1">
                        {m.author_type === 'applicant' ? t.authorApplicant : t.authorStaff} •{' '}
                        {m.created_at.slice(0, 16).replace('T', ' ')}
                      </div>
                      <div className="text-[#081A33]">{m.body}</div>
                    </div>
                  ))
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2 pt-3 border-t border-[#ECE7DC]">
                <form onSubmit={handleTrackReply} className="flex gap-2 flex-1">
                  <input
                    type="text"
                    value={trackReply}
                    onChange={(e) => setTrackReply(e.target.value)}
                    placeholder={t.replyPlaceholder}
                    className="flex-1 rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3.5 py-2.5 text-sm"
                  />
                  <button
                    type="submit"
                    className="px-5 py-2.5 rounded-xl bg-[#0B7A75] text-white text-sm font-bold cursor-pointer"
                  >
                    {t.sendBtn}
                  </button>
                </form>
                <label className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#F5F2EB] border border-[#D8CFC0] text-sm font-semibold text-[#081A33] cursor-pointer">
                  <Upload className="w-4 h-4 text-[#0B7A75]" />
                  <span>{locale === 'ru' ? 'Файл' : locale === 'en' ? 'File' : 'Fayl'}</span>
                  <input
                    type="file"
                    accept=".pdf,.png,.jpg,.jpeg,.txt"
                    className="hidden"
                    onChange={async (e) => {
                      const f = e.target.files?.[0];
                      if (!f) return;
                      try {
                        await api.uploadAnonymousAttachment(trackNum, trackSecret, f);
                        setTrackResult(await api.verifyTracking(trackNum, trackSecret));
                      } catch (err: any) {
                        setTrackError(err.message);
                      }
                      e.target.value = '';
                    }}
                  />
                </label>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ==================== STATS (RECHARTS EXECUTIVE DASHBOARD) ==================== */}
      {tab === 'stats' && stats && (() => {
        const primaryReport = reports[0];
        const repTotal = primaryReport?.summary?.total_received ?? 0;
        const repClosed = primaryReport?.summary?.closed ?? 0;
        const repOpen = primaryReport?.summary?.in_progress ?? 0;
        const repClosedPct = repTotal > 0 ? Math.round((repClosed / repTotal) * 100) : 0;
        const repOpenPct = repTotal > 0 ? 100 - repClosedPct : 0;

        const donutData = [
          {
            name: locale === 'ru' ? 'Завершено' : locale === 'en' ? 'Closed' : 'Yakunlangan',
            value: repClosed,
            color: '#0B7A75',
          },
          {
            name: locale === 'ru' ? 'В работе' : locale === 'en' ? 'In Progress' : 'Jarayonda',
            value: repOpen,
            color: '#C6862E',
          },
        ];

        const shortContourName = (slug: string) => {
          if (slug === 'buxdu') return locale === 'ru' ? 'БухГУ' : 'BuxDU';
          if (slug === 'buxoro-viloyati') return locale === 'ru' ? 'Бухарская обл.' : locale === 'en' ? 'Bukhara Reg.' : 'Buxoro vil.';
          return locale === 'ru' ? 'Республика' : locale === 'en' ? 'Republic' : 'Respublika';
        };

        const contourChartData = (network?.contours || []).map((c: any) => ({
          name: shortContourName(c.slug),
          sectors: c.departments_count || 0,
          risks: c.active_risks_count || 0,
          plans: c.action_plans_count || 0,
        }));

        return (
          <div className="space-y-6 animate-reveal">
            {/* Header + Single Clean Segmented Selector (No Duplicates!) */}
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h2 className="text-2xl sm:text-3xl font-extrabold text-[#081A33] tracking-tight">{t.statsTitle}</h2>
                <p className="text-sm text-slate-600 mt-1">{pickLocalized(meta.organization, locale)}</p>
              </div>

              {(meta.organizations?.length || 0) > 1 && (
                <div className="inline-flex flex-wrap gap-1 p-1 rounded-xl bg-white border border-[#E3DDD1] shadow-xs self-start md:self-auto">
                  {meta.organizations.map((o) => {
                    const active = o.slug === orgSlug;
                    return (
                      <button
                        key={o.slug}
                        type="button"
                        onClick={() => onSelectOrgSlug(o.slug)}
                        className={`px-3.5 py-2 rounded-lg text-xs sm:text-sm font-semibold transition cursor-pointer ${
                          active
                            ? 'bg-[#081A33] text-white shadow-xs'
                            : 'text-slate-700 hover:bg-[#F5F2EB] hover:text-[#081A33]'
                        }`}
                      >
                        {shortContourName(o.slug)}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>

            {/* 4 Clean Executive KPI Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="paper-card rounded-2xl p-5">
                <div className="text-xs font-semibold text-slate-500">
                  {locale === 'ru' ? 'Принято за период' : locale === 'en' ? 'Total Received' : 'Qabul qilingan'}
                </div>
                <div className="text-3xl font-extrabold font-mono text-[#081A33] mt-2">{repTotal}</div>
                <div className="text-xs text-slate-500 mt-1">{primaryReport?.period_label || '—'}</div>
              </div>

              <div className="paper-card rounded-2xl p-5">
                <div className="text-xs font-semibold text-slate-500">
                  {locale === 'ru' ? 'Завершено' : locale === 'en' ? 'Closed' : 'Yakunlangan'}
                </div>
                <div className="flex items-center gap-2.5 mt-2">
                  <span className="text-3xl font-extrabold font-mono text-[#081A33]">{repClosed}</span>
                  <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-[#0B7A75] text-xs font-bold font-mono">
                    {repClosedPct}%
                  </span>
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  {locale === 'ru' ? 'Решено в срок' : locale === 'en' ? 'Resolved cases' : 'Ko‘rib chiqilgan'}
                </div>
              </div>

              <div className="paper-card rounded-2xl p-5">
                <div className="text-xs font-semibold text-slate-500">
                  {locale === 'ru' ? 'В работе' : locale === 'en' ? 'In Progress' : 'Jarayonda'}
                </div>
                <div className="flex items-center gap-2.5 mt-2">
                  <span className="text-3xl font-extrabold font-mono text-[#081A33]">{repOpen}</span>
                  <span className="px-2 py-0.5 rounded-full bg-amber-50 text-[#9A651E] text-xs font-bold font-mono">
                    {repOpenPct}%
                  </span>
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  {locale === 'ru' ? 'Активные проверки' : locale === 'en' ? 'Active reviews' : 'Faol tekshiruvlar'}
                </div>
              </div>

              <div className="paper-card rounded-2xl p-5">
                <div className="text-xs font-semibold text-slate-500">
                  {locale === 'ru' ? 'Онлайн-очередь' : locale === 'en' ? 'Live Queue' : 'Jonli navbat'}
                </div>
                <div className="flex items-center gap-2.5 mt-2">
                  <span className="text-3xl font-extrabold font-mono text-[#081A33]">
                    {stats.total_suppressed ? `< ${stats.privacy_threshold_k}` : stats.total_complaints}
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 text-xs font-bold font-mono">
                    k={stats.privacy_threshold_k}
                  </span>
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  {locale === 'ru' ? 'Порог анонимности' : locale === 'en' ? 'Anonymity threshold' : 'Anonimlik chegarasi'}
                </div>
              </div>
            </div>

            {/* Interactive Recharts Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              {/* Left: Recharts Donut Chart */}
              <div className="lg:col-span-5 paper-card rounded-3xl p-6 flex flex-col justify-between">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-base font-extrabold text-[#081A33]">
                      {locale === 'ru' ? 'Статус рассмотрения' : locale === 'en' ? 'Resolution Breakdown' : 'Ko‘rib chiqish holati'}
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      {primaryReport ? pickLocalized(primaryReport, locale) : '—'}
                    </p>
                  </div>
                  {primaryReport?.summary?.note && (
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded-md bg-amber-50 text-amber-800 border border-amber-200 shrink-0">
                      Demo
                    </span>
                  )}
                </div>

                <div className="relative h-[240px] w-full my-2">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={donutData}
                        dataKey="value"
                        nameKey="name"
                        cx="50%"
                        cy="50%"
                        innerRadius={66}
                        outerRadius={94}
                        paddingAngle={4}
                        cornerRadius={8}
                        stroke="none"
                      >
                        {donutData.map((entry, idx) => (
                          <Cell key={idx} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{
                          borderRadius: '12px',
                          border: '1px solid #E3DDD1',
                          fontSize: '12px',
                          fontWeight: 600,
                        }}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                    <span className="text-3xl font-extrabold font-mono text-[#081A33]">{repClosedPct}%</span>
                    <span className="text-xs font-medium text-slate-500">
                      {locale === 'ru' ? 'завершено' : locale === 'en' ? 'resolved' : 'yakunlangan'}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3 pt-3 border-t border-[#ECE7DC]">
                  {donutData.map((d) => (
                    <div key={d.name} className="flex items-center justify-between px-3 py-2 rounded-xl bg-[#F9F7F2]">
                      <span className="flex items-center gap-2 text-xs font-semibold text-slate-700">
                        <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: d.color }} />
                        {d.name}
                      </span>
                      <span className="font-mono font-bold text-sm text-[#081A33]">{d.value}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Right: Recharts Grouped Bar Chart Across Connected Contours */}
              <div className="lg:col-span-7 paper-card rounded-3xl p-6 flex flex-col justify-between">
                <div>
                  <h3 className="text-base font-extrabold text-[#081A33]">
                    {locale === 'ru'
                      ? 'Инфраструктура контроля по уровням'
                      : locale === 'en'
                      ? 'Governance Coverage by Level'
                      : 'Darajalar bo‘yicha nazorat qamrovi'}
                  </h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {locale === 'ru'
                      ? 'Подключённые подразделения, реестр рисков и планы превентивных мер'
                      : locale === 'en'
                      ? 'Active departments, risk register, and preventive action plans across contours'
                      : 'Ulangan bo‘limlar, xavflar reyestri va profilaktika rejalari'}
                  </p>
                </div>

                <div className="h-[250px] w-full mt-4">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={contourChartData} barGap={6} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#ECE7DC" />
                      <XAxis dataKey="name" tick={{ fill: '#334155', fontSize: 12, fontWeight: 600 }} axisLine={false} tickLine={false} />
                      <YAxis allowDecimals={false} tick={{ fill: '#64748B', fontSize: 12 }} axisLine={false} tickLine={false} />
                      <Tooltip
                        cursor={{ fill: 'rgba(11, 122, 117, 0.06)' }}
                        contentStyle={{
                          borderRadius: '12px',
                          border: '1px solid #E3DDD1',
                          fontSize: '12px',
                          fontWeight: 600,
                        }}
                      />
                      <Bar
                        dataKey="sectors"
                        name={locale === 'ru' ? 'Подразделения' : locale === 'en' ? 'Departments' : 'Bo‘limlar'}
                        fill="#081A33"
                        radius={[6, 6, 0, 0]}
                        maxBarSize={36}
                      />
                      <Bar
                        dataKey="risks"
                        name={locale === 'ru' ? 'Риски' : locale === 'en' ? 'Risks' : 'Xavflar'}
                        fill="#C6862E"
                        radius={[6, 6, 0, 0]}
                        maxBarSize={36}
                      />
                      <Bar
                        dataKey="plans"
                        name={locale === 'ru' ? 'Планы мер' : locale === 'en' ? 'Action Plans' : 'Rejalar'}
                        fill="#0B7A75"
                        radius={[6, 6, 0, 0]}
                        maxBarSize={36}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>

                <div className="flex flex-wrap gap-5 pt-3 border-t border-[#ECE7DC] text-xs font-semibold text-slate-600">
                  <span className="flex items-center gap-1.5">
                    <span className="w-2.5 h-2.5 rounded-xs bg-[#081A33]" />
                    {locale === 'ru' ? 'Подразделения' : locale === 'en' ? 'Departments' : 'Bo‘limlar'}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="w-2.5 h-2.5 rounded-xs bg-[#C6862E]" />
                    {locale === 'ru' ? 'Риски' : locale === 'en' ? 'Risks' : 'Xavflar'}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="w-2.5 h-2.5 rounded-xs bg-[#0B7A75]" />
                    {locale === 'ru' ? 'Планы мер' : locale === 'en' ? 'Action Plans' : 'Profilaktika rejalari'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        );
      })()}

      {/* ==================== RULES / FAQ ==================== */}
      {tab === 'info' && (() => {
        const coreRules = [
          {
            q:
              locale === 'ru'
                ? 'Как работает анонимное обращение?'
                : locale === 'en'
                ? 'How does anonymous reporting work?'
                : 'Anonim murojaat qanday ishlaydi?',
            a:
              locale === 'ru'
                ? 'Регистрация, телефон и email не требуются. После отправки система выдаёт номер дела и одноразовый секретный код. По ним можно проверять статус, отвечать проверяющему и прикреплять файлы.'
                : locale === 'en'
                ? 'No registration, phone, or email is required. After submitting, you receive a case number and a one-time secret key to check status, reply, and attach files.'
                : 'Ro‘yxatdan o‘tish, telefon yoki email talab qilinmaydi. Yuborilgach, murojaat raqami va bir martalik maxfiy kod beriladi — ular orqali holatni ko‘rish va yozishish mumkin.',
          },
          {
            q:
              locale === 'ru'
                ? 'Кто имеет доступ к моему обращению?'
                : locale === 'en'
                ? 'Who can access my report?'
                : 'Murojaatimni kimlar ko‘ra oladi?',
            a:
              locale === 'ru'
                ? 'Только уполномоченные сотрудники антикоррупционного подразделения и назначенный исполнитель после проверки отсутствия конфликта интересов. Руководство и системный администратор не имеют доступа к текстам дел.'
                : locale === 'en'
                ? 'Only authorized anti-corruption unit officers and the assigned caseworker after a conflict-of-interest check. Executive management and system administrators cannot read case contents.'
                : 'Faqat korrupsiyaga qarshi bo‘lim mutaxassislari va manfaatlar to‘qnashuvi tekshirilgan mas’ul ijrochi. Rahbariyat va tizim administratori murojaatlar matnini ko‘ra olmaydi.',
          },
          {
            q:
              locale === 'ru'
                ? 'Как защищены прикреплённые фотографии и документы?'
                : locale === 'en'
                ? 'How are attached photos and documents protected?'
                : 'Biriktirilgan rasm va fayllar qanday himoyalanadi?',
            a:
              locale === 'ru'
                ? 'При загрузке изображений (JPG/PNG) сервер автоматически удаляет метаданные EXIF и GPS-координаты камеры. Файлы проверяются по формату и хранятся вне публичного доступа.'
                : locale === 'en'
                ? 'Uploaded images (JPG/PNG) are re-encoded on the server to strip EXIF camera metadata and GPS coordinates. Files are validated and stored outside the public web root.'
                : 'Yuklangan rasmlardagi (JPG/PNG) kamera modeli va GPS metama’lumotlari serverda avtomatik o‘chiriladi. Fayllar yopiq omborda saqlanadi.',
          },
          {
            q:
              locale === 'ru'
                ? 'Какие сроки рассмотрения обращений?'
                : locale === 'en'
                ? 'What are the review timelines?'
                : 'Murojaatni ko‘rib chiqish muddatlari qanday?',
            a:
              locale === 'ru'
                ? 'Первичная проверка проводится в течение 2 рабочих дней, основное рассмотрение — до 15 календарных дней (в зависимости от категории). Все смены статусов фиксируются с указанием причины.'
                : locale === 'en'
                ? 'Initial triage is targeted within 2 business days and full review within 15 calendar days depending on category. Every status transition requires a recorded reason.'
                : 'Dastlabki tekshiruv 2 ish kuni, asosiy ko‘rib chiqish esa toifaga qarab 15 kalendar kungacha davom etadi. Har bir holat o‘zgarishi asos bilan qayd etiladi.',
          },
        ];

        return (
          <div className="space-y-6 animate-reveal">
            <div>
              <h2 className="text-2xl sm:text-3xl font-extrabold text-[#081A33] tracking-tight">
                {locale === 'ru' ? 'Правила и ответы на вопросы' : locale === 'en' ? 'Rules & Frequently Asked Questions' : 'Qoidalar va ko‘p so‘raladigan savollar'}
              </h2>
              <p className="text-sm text-slate-600 mt-1">{pickLocalized(meta.organization, locale)}</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              {/* Left 7 cols: Structured FAQ & Contour Briefings */}
              <div className="lg:col-span-7 space-y-4">
                {coreRules.map((item, idx) => (
                  <div key={idx} className="paper-card rounded-2xl p-6 space-y-2">
                    <div className="flex items-start gap-3">
                      <span className="w-7 h-7 rounded-lg bg-[#081A33] text-white text-xs font-bold flex items-center justify-center shrink-0 mt-0.5">
                        {idx + 1}
                      </span>
                      <div>
                        <h3 className="font-bold text-base text-[#081A33]">{item.q}</h3>
                        <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">{item.a}</p>
                      </div>
                    </div>
                  </div>
                ))}

                {content.map((c) => (
                  <div key={c.id} className="paper-card rounded-2xl p-6 space-y-2 border-l-4 border-l-[#0B7A75]">
                    <h3 className="font-bold text-base text-[#081A33]">{pickLocalized(c, locale)}</h3>
                    <p className="text-sm text-slate-600 leading-relaxed">
                      {locale === 'ru' ? c.body_ru : locale === 'en' ? c.body_en : c.body_uz}
                    </p>
                  </div>
                ))}
              </div>

              {/* Right 5 cols: Legal Notice & Quick Action */}
              <aside className="lg:col-span-5 space-y-4">
                <div className="paper-card rounded-3xl p-6 space-y-4">
                  <div className="flex items-center gap-2.5 text-[#081A33] font-extrabold text-base">
                    <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0" />
                    <span>
                      {locale === 'ru' ? 'Правовое уведомление' : locale === 'en' ? 'Legal Notice' : 'Huquqiy eslatma'}
                    </span>
                  </div>
                  <p className="text-sm text-slate-600 leading-relaxed bg-amber-50/70 border border-amber-200 rounded-2xl p-4">
                    {legalText}
                  </p>
                  <div className="grid grid-cols-2 gap-3 pt-1">
                    <div className="p-3.5 rounded-2xl bg-[#F9F7F2] border border-[#E3DDD1]">
                      <div className="text-xs text-slate-500">
                        {locale === 'ru' ? 'Первичная проверка' : locale === 'en' ? 'Initial triage' : 'Dastlabki tekshiruv'}
                      </div>
                      <div className="text-lg font-extrabold font-mono text-[#081A33] mt-0.5">
                        2 {locale === 'ru' ? 'раб. дня' : locale === 'en' ? 'days' : 'ish kuni'}
                      </div>
                    </div>
                    <div className="p-3.5 rounded-2xl bg-[#F9F7F2] border border-[#E3DDD1]">
                      <div className="text-xs text-slate-500">
                        {locale === 'ru' ? 'Срок рассмотрения' : locale === 'en' ? 'Review SLA' : 'Ko‘rib chiqish'}
                      </div>
                      <div className="text-lg font-extrabold font-mono text-[#081A33] mt-0.5">
                        15 {locale === 'ru' ? 'дней' : locale === 'en' ? 'days' : 'kun'}
                      </div>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => setTab('submit')}
                    className="w-full py-3 rounded-xl bg-[#081A33] hover:bg-[#102A4C] text-white text-sm font-bold inline-flex items-center justify-center gap-2 transition cursor-pointer"
                  >
                    <span>{t.ctaSubmit}</span>
                    <ArrowRight className="w-4 h-4 text-[#5EEAD4]" />
                  </button>
                </div>
              </aside>
            </div>
          </div>
        );
      })()}
    </div>
  );
}
