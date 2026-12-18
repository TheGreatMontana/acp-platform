import React, { useState } from 'react';
import { Lock, ShieldCheck, ArrowLeft, KeyRound, CheckCircle2 } from 'lucide-react';
import { api } from '../api/client';
import { type Locale, UI_TEXT } from '../i18n/translations';
import { GirihStarWatermark } from './ArtShapes';

interface Props {
  locale: Locale;
  environment?: string;
  onSuccess: () => void;
  onCancel: () => void;
}

const DEV_ACCOUNTS = [
  { roleTag: 'Student', label: 'Talaba / Студент БухГУ (без MFA)', email: 'student@demo.buxdu.uz', pass: 'StudentPass123!' },
  { roleTag: 'Caseworker', label: 'Ijrochi / Исполнитель БухГУ (без MFA)', email: 'caseworker@demo.buxdu.uz', pass: 'Caseworker123!' },
  { roleTag: 'BuxDU Unit', label: 'Комплаенс-отдел БухГУ (MFA)', email: 'unit@demo.buxdu.uz', pass: 'UnitOfficer123!' },
  { roleTag: 'Rectorate', label: 'Руководство / Ректорат (MFA)', email: 'rector@demo.buxdu.uz', pass: 'Management123!' },
  { roleTag: 'SysAdmin', label: 'Системный администратор (MFA)', email: 'admin@demo.buxdu.uz', pass: 'SysAdmin123!' },
  { roleTag: 'Auditor', label: 'Независимый аудитор (MFA)', email: 'auditor@demo.buxdu.uz', pass: 'SysAuditor123!' },
  { roleTag: 'Buxoro Reg', label: 'Контур Бухарской области (MFA)', email: 'region.unit@demo.buxoro.uz', pass: 'UnitOfficer123!' },
  { roleTag: 'Republic UZ', label: 'Республиканский контур РУз (MFA)', email: 'republic.unit@demo.gov.uz', pass: 'UnitOfficer123!' },
];

export default function LoginView({ locale, environment = 'development', onSuccess, onCancel }: Props) {
  const t = UI_TEXT[locale];
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [pendingToken, setPendingToken] = useState<string | null>(null);
  const [devTotpHint, setDevTotpHint] = useState<string | null>(null);
  const [mfaCode, setMfaCode] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.login(email, password);
      if (res.mfa_required && res.pending_token) {
        setPendingToken(res.pending_token);
        setDevTotpHint(res.dev_totp_code || null);
        if (res.dev_totp_code) setMfaCode(res.dev_totp_code);
      } else {
        onSuccess();
      }
    } catch (err: any) {
      setError(err.message || 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  const handleMfa = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pendingToken) return;
    setError('');
    setLoading(true);
    try {
      await api.verifyMfa(pendingToken, mfaCode);
      onSuccess();
    } catch (err: any) {
      setError(err.message || 'Invalid MFA code');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="w-full max-w-6xl mx-auto my-8 px-4 sm:px-6 lg:px-10 animate-reveal">
      <div className="paper-card rounded-3xl overflow-hidden grid grid-cols-1 lg:grid-cols-12">
        {/* Left Architectural Showcase Column */}
        <div className="lg:col-span-5 relative bg-[#081A33] text-white p-8 flex flex-col justify-between overflow-hidden">
          <div className="pointer-events-none absolute -right-20 -bottom-20 text-[#7CE2DC]/15">
            <GirihStarWatermark className="w-72 h-72 animate-spin-very-slow" />
          </div>

          <div className="relative space-y-4">
            <button
              onClick={onCancel}
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-300 hover:text-white cursor-pointer"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>{t.backToPortal}</span>
            </button>

            <div className="pt-2">
              <span className="font-editorial italic text-xl text-[#E5A94E]">
                {locale === 'ru' ? 'Защищённый контур' : locale === 'en' ? 'Zero-Trust Access' : 'Himoyalangan tizim'}
              </span>
              <h2 className="text-2xl font-extrabold tracking-tight mt-1 leading-snug">
                {locale === 'ru'
                  ? 'Строгое разделение полномочий и защита тайны'
                  : locale === 'en'
                  ? 'Strict Role Separation & Whistleblower Vault'
                  : 'Vakolatlarning qat’iy ajratilishi va maxfiylik'}
              </h2>
            </div>

            <div className="rounded-2xl overflow-hidden border border-white/15 bg-[#102A4C]/60 shadow-lg my-4">
              <img
                src="/art/acp-secure-submit.jpg"
                alt="Protected Reporting Shield"
                className="w-full h-44 object-cover"
              />
            </div>
          </div>

          <div className="relative space-y-2 text-xs text-slate-300 border-t border-white/10 pt-4">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-[#38D399] shrink-0" />
              <span>
                {locale === 'ru'
                  ? 'Ректорат и сисадмин изолированы от текста жалоб'
                  : locale === 'en'
                  ? 'Management & SysAdmin isolated from raw case details'
                  : 'Rektorat va tizim admini murojaatlar matnidan ajratilgan'}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-[#38D399] shrink-0" />
              <span>
                {locale === 'ru'
                  ? 'Обязательная двухфакторная защита TOTP MFA'
                  : locale === 'en'
                  ? 'Mandatory 160-bit TOTP MFA for privileged roles'
                  : 'Mas’ul rollar uchun majburiy ikki bosqichli TOTP MFA'}
              </span>
            </div>
          </div>
        </div>

        {/* Right Sign-In & Role Switcher Column */}
        <div className="lg:col-span-7 p-7 sm:p-10 bg-white flex flex-col justify-center space-y-6">
          <div className="flex items-center gap-3.5">
            <div className="w-11 h-11 rounded-2xl bg-[#F5F2EB] border border-[#E3DDD1] text-[#081A33] flex items-center justify-center">
              {pendingToken ? <ShieldCheck className="w-5 h-5 text-[#0B7A75]" /> : <Lock className="w-5 h-5 text-[#081A33]" />}
            </div>
            <div>
              <h1 className="text-xl font-extrabold text-[#081A33]">{pendingToken ? t.mfaTitle : t.loginTitle}</h1>
              <p className="text-xs text-slate-500">{pendingToken ? t.mfaHint : 'ACP · Anti-Corruption Platform'}</p>
            </div>
          </div>

          {!pendingToken ? (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">{t.emailLabel}</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@demo.buxdu.uz"
                  required
                  className="w-full rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] focus:bg-white focus:border-[#0B7A75] focus:outline-none px-3.5 py-2.5 text-sm transition"
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">{t.passwordLabel}</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  className="w-full rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] focus:bg-white focus:border-[#0B7A75] focus:outline-none px-3.5 py-2.5 text-sm transition"
                />
              </div>
              {error && (
                <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs font-bold text-rose-800">
                  {error}
                </div>
              )}
              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 rounded-xl bg-[#081A33] hover:bg-[#102A4C] text-white text-sm font-bold transition shadow-sm cursor-pointer"
              >
                {loading ? '...' : t.signIn}
              </button>
            </form>
          ) : (
            <form onSubmit={handleMfa} className="space-y-4">
              {devTotpHint && (
                <div className="p-3 rounded-xl bg-amber-50/90 border border-amber-200 text-xs text-amber-950 flex items-center justify-between">
                  <span className="flex items-center gap-1.5">
                    <KeyRound className="w-3.5 h-3.5 text-amber-700" />
                    <span>
                      {locale === 'uz'
                        ? 'DEV TOTP kod (30 soniyalik):'
                        : locale === 'ru'
                        ? 'DEV TOTP-код (30 сек.):'
                        : 'DEV TOTP code (30s):'}{' '}
                      <strong className="font-mono text-sm">{devTotpHint}</strong>
                    </span>
                  </span>
                  <button
                    type="button"
                    onClick={() => setMfaCode(devTotpHint)}
                    className="px-2.5 py-1 rounded-lg bg-white border border-amber-300 text-[#0B7A75] font-bold hover:bg-amber-100/50 cursor-pointer"
                  >
                    {locale === 'uz' ? 'To‘ldirish' : locale === 'ru' ? 'Подставить' : 'Autofill'}
                  </button>
                </div>
              )}
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">{t.mfaCodeLabel}</label>
                <input
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  value={mfaCode}
                  onChange={(e) => setMfaCode(e.target.value)}
                  required
                  className="w-full rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] focus:bg-white focus:border-[#0B7A75] focus:outline-none px-3 py-3 text-center font-mono text-xl tracking-[0.35em] font-bold text-[#081A33]"
                />
              </div>
              {error && (
                <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs font-bold text-rose-800">
                  {error}
                </div>
              )}
              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 rounded-xl bg-[#0B7A75] hover:bg-[#096561] text-white text-sm font-bold transition shadow-sm cursor-pointer"
              >
                {t.verifyMfaBtn}
              </button>
            </form>
          )}

          {environment !== 'production' && (
            <div className="pt-5 border-t border-[#ECE7DC]">
              <div className="text-xs font-bold text-[#9A651E] mb-2.5">
                {t.devAccountsTitle}
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                {DEV_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.email}
                    type="button"
                    onClick={() => {
                      setPendingToken(null);
                      setEmail(acc.email);
                      setPassword(acc.pass);
                    }}
                    className="text-left p-3 rounded-xl bg-[#F9F7F2] hover:bg-[#F0ECE1] border border-[#E3DDD1] transition group cursor-pointer"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-mono font-bold px-2 py-0.5 rounded bg-[#081A33]/10 text-[#081A33] group-hover:bg-[#081A33] group-hover:text-white transition">
                        {acc.roleTag}
                      </span>
                      <span className="text-xs font-mono text-slate-500 truncate">{acc.email.split('@')[0]}</span>
                    </div>
                    <div className="text-xs font-semibold text-slate-700 mt-1.5 truncate">{acc.label}</div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
