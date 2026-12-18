import { useEffect, useState } from 'react';
import {
  Briefcase,
  FileText,
  ShieldAlert,
  ClipboardList,
  BarChart3,
  Users,
  ShieldCheck,
  Bell,
  Eye,
  CheckCircle2,
  AlertTriangle,
  Upload,
  Download,
  UserPlus,
  Plus,
  Sparkles,
  GitBranch,
  Flame,
  Link2,
  Menu,
  X,
} from 'lucide-react';
import { api, type UserProfile } from '../api/client';
import { type Locale, tMode, tRiskLevel, tRole, tStatus, UI_TEXT } from '../i18n/translations';
import { CompletenessRing } from './ArtShapes';

interface Props {
  user: UserProfile;
  locale: Locale;
  onBackToPortal: () => void;
}

export default function WorkspaceApp({ user, locale, onBackToPortal }: Props) {
  const t = UI_TEXT[locale];
  const has = (p: string) => user.permissions.includes(p);

  const navItems = [
    has('cases.read_own') && { id: 'cabinet', label: t.tabCabinet, icon: FileText },
    has('cases.read_assigned') && {
      id: 'cases',
      label: has('cases.triage_and_assign') ? t.tabCasesAll : t.tabCasesAssigned,
      icon: Briefcase,
    },
    has('risks.read') && { id: 'risks', label: t.tabRisks, icon: ShieldAlert },
    has('action_plans.read') && { id: 'plans', label: t.tabPlans, icon: ClipboardList },
    has('analytics.read_aggregated') && { id: 'analytics', label: t.tabAnalytics, icon: BarChart3 },
    has('system.manage_users_roles') && { id: 'admin', label: t.tabAdmin, icon: Users },
    has('audit.read_and_export') && { id: 'audit', label: t.tabAudit, icon: ShieldCheck },
    { id: 'notifications', label: t.tabNotifications, icon: Bell },
  ].filter(Boolean) as Array<{ id: string; label: string; icon: any }>;

  const [tab, setTab] = useState(navItems[0]?.id || 'notifications');
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Student / Employee Cabinet state
  const [myCases, setMyCases] = useState<any[]>([]);
  const [selectedMyCase, setSelectedMyCase] = useState<any>(null);
  const [myReplyText, setMyReplyText] = useState('');

  // Case Management state
  const [cases, setCases] = useState<any[]>([]);
  const [caseFilter, setCaseFilter] = useState<string>('all');
  const [assignees, setAssignees] = useState<
    Array<{ id: string; full_name: string; email: string; department_id: string | null; coi_flag: string | null }>
  >([]);
  const [selectedCase, setSelectedCase] = useState<any>(null);
  const [revealedIdentity, setRevealedIdentity] = useState<any>(null);
  const [statusTo, setStatusTo] = useState('in_progress');
  const [statusReason, setStatusReason] = useState('');
  const [msgText, setMsgText] = useState('');
  const [noteText, setNoteText] = useState('');

  // Smart COI Assignment state
  const [assigneeId, setAssigneeId] = useState('');
  const [coiChecked, setCoiChecked] = useState(false);
  const [coiNotes, setCoiNotes] = useState('');
  const [assignReason, setAssignReason] = useState('');

  // Risk Create state
  const [risks, setRisks] = useState<any[]>([]);
  const [showAddRisk, setShowAddRisk] = useState(false);
  const [newRisk, setNewRisk] = useState({
    department_id: '',
    process_name: '',
    risk_category: '',
    description: '',
    root_cause: '',
    potential_impact: '',
    probability_score: 3,
    impact_score: 3,
    rationale: '',
  });

  // Action plans & Analytics
  const [plans, setPlans] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);

  // Admin state
  const [adminUsers, setAdminUsers] = useState<any[]>([]);
  const [adminDepts, setAdminDepts] = useState<any[]>([]);
  const [adminCats, setAdminCats] = useState<any[]>([]);
  const [newUser, setNewUser] = useState({ full_name: '', email: '', password: '', role_code: 'caseworker' });
  const [provisionedMfaSecret, setProvisionedMfaSecret] = useState<{ email: string; secret: string } | null>(null);

  // Audit & Notifications
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [chainStatus, setChainStatus] = useState<{ intact: boolean; checked_entries: number } | null>(null);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [feedback, setFeedback] = useState<{ text: string; isError?: boolean } | null>(null);

  const notify = (text: string, isError = false) => {
    setFeedback({ text, isError });
    setTimeout(() => setFeedback(null), 5000);
  };

  const loadTabData = async (activeTab: string) => {
    try {
      if (activeTab === 'cabinet' && has('cases.read_own')) setMyCases(await api.getMyComplaints());
      if (activeTab === 'cases' && has('cases.read_assigned')) setCases(await api.listCases());
      if (activeTab === 'risks' && has('risks.read')) setRisks(await api.listRisks());
      if (activeTab === 'plans' && has('action_plans.read')) setPlans(await api.listActionPlans());
      if (activeTab === 'analytics' && has('analytics.read_aggregated')) setAnalytics(await api.getAnalyticsOverview());
      if (activeTab === 'admin' && has('system.manage_users_roles')) {
        const [u, d, c] = await Promise.all([
          api.adminListUsers(),
          api.adminListDepartments(),
          api.adminListCategories(),
        ]);
        setAdminUsers(u);
        setAdminDepts(d);
        setAdminCats(c);
      }
      if (activeTab === 'audit' && has('audit.read_and_export')) {
        setAuditLogs(await api.getAuditLogs());
        setChainStatus(await api.verifyAuditChain());
      }
      if (activeTab === 'notifications') setNotifications(await api.getMyNotifications());
    } catch (e: any) {
      notify(e.message, true);
    }
  };

  useEffect(() => {
    loadTabData(tab);
  }, [tab]);

  const openCase = async (id: string) => {
    setRevealedIdentity(null);
    const detail = await api.getCaseDetail(id);
    setSelectedCase(detail);
    if (detail.allowed_next_statuses?.length > 0) {
      setStatusTo(detail.allowed_next_statuses[0]);
    }
    if (has('cases.triage_and_assign')) {
      const list = await api.listAssignees(id);
      setAssignees(list);
      const cleanFirst = list.find((a) => !a.coi_flag) || list[0];
      if (cleanFirst) setAssigneeId(cleanFirst.id);
    }
  };

  const openMyCase = async (id: string) => {
    setSelectedMyCase(await api.getMyComplaintDetail(id));
  };

  const catName = (c: any) =>
    locale === 'ru' ? c.category_name_ru : locale === 'en' ? c.category_name_en : c.category_name_uz;

  const formatNotifTitle = (n: any) => {
    const ref = n.entity_ref || '';
    if (n.event_type === 'new_complaint') {
      return locale === 'ru'
        ? `Новое обращение ожидает проверки: ${ref}`
        : locale === 'en'
        ? `New case awaiting triage: ${ref}`
        : `Yangi murojaat tekshiruvni kutmoqda: ${ref}`;
    }
    if (n.event_type === 'case_assigned') {
      return locale === 'ru'
        ? `Вам назначено дело`
        : locale === 'en'
        ? `A case has been assigned to you`
        : `Sizga yangi murojaat biriktirildi`;
    }
    if (n.event_type === 'status_updated') {
      return locale === 'ru'
        ? `Обновлён статус вашего обращения`
        : locale === 'en'
        ? `Your report status was updated`
        : `Murojaatingiz holati yangilandi`;
    }
    if (n.event_type === 'new_message') {
      return locale === 'ru'
        ? `Новое сообщение по вашему обращению`
        : locale === 'en'
        ? `New message on your report`
        : `Murojaatingiz bo‘yicha yangi xabar`;
    }
    return n.safe_title;
  };

  const selectedAssignee = assignees.find((a) => a.id === assigneeId);
  const filteredCases =
    caseFilter === 'all' ? cases : cases.filter((c) => c.status === caseFilter);

  const initials = user.full_name
    .split(' ')
    .map((w) => w[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="w-full max-w-[1760px] mx-auto px-4 sm:px-6 lg:px-10 py-6 flex flex-col lg:flex-row gap-6">
      {/* Architectural Deep-Cobalt Sidebar */}
      <aside className="lg:w-64 xl:w-72 shrink-0 space-y-4">
        <div className="relative rounded-2xl bg-[#081A33] text-white p-5 overflow-hidden shadow-md border border-[#1A3354]">
          <div className="relative flex items-center gap-3.5">
            <div className="w-11 h-11 rounded-xl bg-[#0B7A75] border border-white/20 flex items-center justify-center font-extrabold text-sm">
              {initials}
            </div>
            <div className="min-w-0">
              <div className="font-bold text-sm text-white truncate">{user.full_name}</div>
              <div className="text-xs text-slate-300 font-mono truncate">{user.email}</div>
            </div>
          </div>

          <div className="relative mt-3.5 pt-3.5 border-t border-white/10 flex flex-wrap gap-1.5">
            {user.roles.map((r) => (
              <span
                key={r}
                className="text-xs font-semibold px-2.5 py-1 rounded-full bg-[#E5A94E]/20 text-[#F6D7A7] border border-[#E5A94E]/40"
              >
                {tRole(r, locale)}
              </span>
            ))}
          </div>
        </div>

        {/* Mobile Workspace Menu Toggle */}
        <button
          type="button"
          onClick={() => setSidebarOpen((v) => !v)}
          className="lg:hidden w-full flex items-center justify-between px-4 py-3 rounded-2xl bg-white border border-[#E3DDD1] text-sm font-bold text-[#081A33] shadow-xs cursor-pointer"
        >
          <span>{navItems.find((n) => n.id === tab)?.label || t.workspace}</span>
          {sidebarOpen ? <X className="w-4 h-4 text-[#0B7A75]" /> : <Menu className="w-4 h-4 text-[#0B7A75]" />}
        </button>

        <nav className={`${sidebarOpen ? 'block' : 'hidden'} lg:block paper-card rounded-2xl p-2.5 space-y-1`}>
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  setTab(item.id);
                  setSelectedCase(null);
                  setSelectedMyCase(null);
                  setSidebarOpen(false);
                }}
                className={`w-full flex items-center gap-3 px-3.5 py-3 rounded-2xl text-sm font-bold transition-all cursor-pointer ${
                  active
                    ? 'bg-[#081A33] text-white shadow-sm'
                    : 'text-slate-700 hover:bg-[#F5F2EB] hover:text-[#081A33]'
                }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-[#5EEAD4]' : 'text-[#0B7A75]'}`} />
                <span className="text-left">{item.label}</span>
              </button>
            );
          })}
        </nav>

        <button
          onClick={onBackToPortal}
          className="w-full py-2.5 rounded-2xl bg-white/70 hover:bg-white border border-[#E3DDD1] text-xs font-bold text-slate-700 hover:text-[#081A33] inline-flex items-center justify-center transition cursor-pointer"
        >
          <span>{t.backToPortal}</span>
        </button>
      </aside>

      {/* Main Studio Content */}
      <main className="flex-1 min-w-0 space-y-5">
        {feedback && (
          <div
            className={`p-3.5 rounded-2xl border text-xs font-bold animate-reveal ${
              feedback.isError
                ? 'bg-rose-50 border-rose-200 text-rose-800'
                : 'bg-[#0B7A75]/10 border-[#0B7A75]/30 text-[#081A33]'
            }`}
          >
            {feedback.text}
          </div>
        )}

        {/* ==================== PERSONAL CABINET ==================== */}
        {tab === 'cabinet' && !selectedMyCase && (
          <div className="paper-card rounded-3xl p-6 sm:p-8 animate-reveal">
            <div className="mb-5">
              <span className="font-editorial italic text-lg text-[#9A651E]">
                {locale === 'ru' ? 'Личный защищённый архив' : locale === 'en' ? 'Personal Vault' : 'Shaxsiy himoyalangan kabinet'}
              </span>
              <h2 className="text-xl font-extrabold text-[#081A33]">{t.myComplaintsTitle}</h2>
            </div>

            {myCases.length === 0 ? (
              <p className="text-sm text-slate-500">{t.noMyComplaints}</p>
            ) : (
              <div className="space-y-2.5">
                {myCases.map((c) => (
                  <div
                    key={c.id}
                    onClick={() => openMyCase(c.id)}
                    className="p-4 rounded-2xl border border-[#E3DDD1] bg-[#FCFBF8] hover:bg-white hover:border-[#0B7A75] transition flex items-center justify-between cursor-pointer"
                  >
                    <div>
                      <div className="font-mono font-extrabold text-sm text-[#081A33]">{c.public_number}</div>
                      <div className="text-xs text-slate-500 mt-0.5">
                        {locale === 'ru' ? c.category.name_ru : locale === 'en' ? c.category.name_en : c.category.name_uz}{' '}
                        • {c.created_at.slice(0, 16).replace('T', ' ')}
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="px-3 py-1 rounded-full bg-[#F5F2EB] border border-[#E3DDD1] text-xs font-bold text-[#081A33]">
                        {tStatus(c.status, locale)}
                      </span>
                      <span className="text-xs font-bold text-[#0B7A75]">{t.openBtn}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {tab === 'cabinet' && selectedMyCase && (
          <div className="paper-card rounded-3xl p-6 sm:p-8 space-y-5 animate-reveal">
            <div className="flex items-center justify-between border-b border-[#ECE7DC] pb-4">
              <div>
                <button
                  onClick={() => setSelectedMyCase(null)}
                  className="text-xs font-semibold text-slate-500 hover:text-[#081A33] cursor-pointer"
                >
                  {t.backBtn}
                </button>
                <h2 className="text-xl font-extrabold text-[#081A33] font-mono mt-1">{selectedMyCase.public_number}</h2>
              </div>
              <span className="px-3.5 py-1.5 rounded-full bg-[#0B7A75]/10 text-[#0B7A75] border border-[#0B7A75]/30 text-xs font-extrabold">
                {tStatus(selectedMyCase.status, locale)}
              </span>
            </div>

            <div className="p-4 rounded-2xl bg-[#F9F7F2] border border-[#E3DDD1] text-sm leading-relaxed">
              {selectedMyCase.description}
            </div>

            {selectedMyCase.attachments?.length > 0 && (
              <div className="text-xs text-slate-600 bg-[#F5F2EB] px-3.5 py-2.5 rounded-xl">
                <strong>{locale === 'ru' ? 'Файлы:' : locale === 'en' ? 'Files:' : 'Fayllar:'}</strong>{' '}
                {selectedMyCase.attachments.map((a: any) => a.filename).join(', ')}
              </div>
            )}

            <div className="space-y-2.5">
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-500">{t.messagesTitle}</h3>
              {selectedMyCase.messages.length === 0 ? (
                <p className="text-sm text-slate-500">{t.noMessages}</p>
              ) : (
                selectedMyCase.messages.map((m: any) => (
                  <div
                    key={m.id}
                    className={`p-3.5 rounded-2xl text-sm border ${
                      m.author_type === 'applicant'
                        ? 'bg-[#0B7A75]/8 border-[#0B7A75]/25 ml-6'
                        : 'bg-[#F9F7F2] border-[#E3DDD1] mr-6'
                    }`}
                  >
                    <div className="text-[11px] font-bold text-slate-500 mb-1">
                      {m.author_type === 'applicant' ? t.authorApplicant : t.authorStaff} •{' '}
                      {m.created_at.slice(0, 16).replace('T', ' ')}
                    </div>
                    <div>{m.body}</div>
                  </div>
                ))
              )}
            </div>

            <div className="flex flex-wrap gap-2 pt-3 border-t border-[#ECE7DC]">
              <input
                value={myReplyText}
                onChange={(e) => setMyReplyText(e.target.value)}
                placeholder={t.replyPlaceholder}
                className="flex-1 rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3.5 py-2 text-sm"
              />
              <button
                onClick={async () => {
                  if (!myReplyText.trim()) return;
                  await api.replyMyComplaint(selectedMyCase.id, myReplyText);
                  setMyReplyText('');
                  await openMyCase(selectedMyCase.id);
                }}
                className="px-4 py-2 rounded-xl bg-[#0B7A75] hover:bg-[#096561] text-white text-sm font-bold cursor-pointer"
              >
                {t.sendBtn}
              </button>
              <label className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#F5F2EB] hover:bg-[#EAE3D2] border border-[#D8CFC0] text-xs font-bold text-[#081A33] cursor-pointer">
                <Upload className="w-3.5 h-3.5 text-[#0B7A75]" />
                <span>+ Fayl</span>
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.txt"
                  className="hidden"
                  onChange={async (e) => {
                    const f = e.target.files?.[0];
                    if (!f) return;
                    try {
                      const res = await api.uploadMyComplaintAttachment(selectedMyCase.id, f);
                      notify(
                        res.exif_metadata_stripped ? 'Fayl yuklandi (EXIF/GPS tozalandi).' : 'Fayl yuklandi.'
                      );
                      await openMyCase(selectedMyCase.id);
                    } catch (err: any) {
                      notify(err.message, true);
                    }
                    e.target.value = '';
                  }}
                />
              </label>
            </div>
          </div>
        )}

        {/* ==================== CASE MANAGEMENT LIST ==================== */}
        {tab === 'cases' && !selectedCase && (
          <div className="paper-card rounded-3xl p-6 sm:p-8 space-y-5 animate-reveal">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <span className="font-editorial italic text-lg text-[#9A651E]">
                  {locale === 'ru' ? 'Реестр обращений' : locale === 'en' ? 'Case Registry' : 'Murojaatlar reyestri'}
                </span>
                <h2 className="text-xl font-extrabold text-[#081A33]">
                  {t.casesTitle} <span className="font-mono text-base text-slate-400">({filteredCases.length})</span>
                </h2>
              </div>

              {/* Quick Filter Pills */}
              <div className="flex flex-wrap gap-1.5">
                {['all', 'new', 'assigned', 'in_progress', 'closed'].map((st) => (
                  <button
                    key={st}
                    onClick={() => setCaseFilter(st)}
                    className={`px-3 py-1.5 rounded-full text-xs font-bold transition cursor-pointer ${
                      caseFilter === st
                        ? 'bg-[#081A33] text-white'
                        : 'bg-[#F5F2EB] text-slate-700 hover:bg-[#EAE3D2]'
                    }`}
                  >
                    {st === 'all'
                      ? locale === 'ru'
                        ? 'Все'
                        : locale === 'en'
                        ? 'All'
                        : 'Barchasi'
                      : tStatus(st, locale)}
                  </button>
                ))}
              </div>
            </div>

            {filteredCases.length === 0 ? (
              <p className="text-sm text-slate-500">{t.noCases}</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#ECE7DC] text-xs text-slate-600 font-semibold">
                      <th className="py-3">{t.colNumber}</th>
                      <th className="py-3">{t.colMode}</th>
                      <th className="py-3">{t.colCategory}</th>
                      <th className="py-3">{t.colStatus}</th>
                      <th className="py-3 text-right">{t.colAction}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F1EDE4]">
                    {filteredCases.map((c) => (
                      <tr
                        key={c.id}
                        onClick={() => openCase(c.id)}
                        className="hover:bg-[#F9F7F2] transition cursor-pointer"
                      >
                        <td className="py-3.5 font-mono font-extrabold text-[#081A33]">{c.public_number}</td>
                        <td className="py-3.5 text-xs font-semibold text-slate-600">{tMode(c.mode, locale)}</td>
                        <td className="py-3.5 font-medium text-slate-800">{catName(c)}</td>
                        <td className="py-3.5">
                          <span className="px-2.5 py-1 rounded-full bg-[#F5F2EB] border border-[#E3DDD1] text-xs font-bold text-[#081A33]">
                            {tStatus(c.status, locale)}
                          </span>
                        </td>
                        <td className="py-3.5 text-right">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              openCase(c.id);
                            }}
                            className="px-3 py-1 rounded-lg bg-[#0B7A75]/10 text-[#0B7A75] font-bold text-xs hover:bg-[#0B7A75] hover:text-white transition cursor-pointer"
                          >
                            {t.openBtn}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* ==================== CASE DETAIL + SMART TRIAGE COPILOT ==================== */}
        {tab === 'cases' && selectedCase && (
          <div className="paper-card rounded-3xl p-6 sm:p-8 space-y-6 animate-reveal">
            <div className="flex items-center justify-between border-b border-[#ECE7DC] pb-4">
              <div>
                <button
                  onClick={() => setSelectedCase(null)}
                  className="text-xs font-bold text-slate-500 hover:text-[#081A33] cursor-pointer"
                >
                  {t.backBtn}
                </button>
                <div className="flex items-center gap-2.5 mt-1">
                  <h2 className="text-xl font-extrabold text-[#081A33] font-mono">{selectedCase.public_number}</h2>
                  <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-[#F5F2EB] border border-[#E3DDD1] text-slate-600">
                    {tMode(selectedCase.mode, locale)}
                  </span>
                </div>
              </div>
              <span className="px-4 py-1.5 rounded-full bg-[#0B7A75]/12 text-[#0B7A75] border border-[#0B7A75]/30 text-xs font-extrabold">
                {tStatus(selectedCase.status, locale)}
              </span>
            </div>

            {/* SMART TRIAGE COPILOT PANEL WITH ANIMATED RADIAL RING */}
            {selectedCase.advisory && (
              <div className="p-5 rounded-2xl bg-gradient-to-r from-[#F5F2EB] via-white to-[#0B7A75]/[0.07] border border-[#D4CBB8] space-y-3.5">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="flex items-center gap-3.5">
                    <CompletenessRing score={selectedCase.advisory.completeness_score} size={56} />
                    <div>
                      <div className="flex items-center gap-1.5 text-xs font-extrabold text-[#081A33]">
                        <Sparkles className="w-4 h-4 text-[#0B7A75]" />
                        <span>
                          {locale === 'ru'
                            ? 'Умный ассистент проверки (Рекомендательный сигнал — не является решением)'
                            : locale === 'en'
                            ? 'Smart Triage Copilot (Advisory Only — Human Review Required)'
                            : 'Aqlli tahlil yordamchisi (Faqat tavsiya — qarorni inson qabul qiladi)'}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-600 mt-0.5">
                        {locale === 'ru' ? 'Индекс информативности:' : locale === 'en' ? 'Completeness:' : 'To‘liqlik:'}{' '}
                        <strong className="font-mono text-[#081A33]">{selectedCase.advisory.completeness_score}%</strong>
                      </div>
                    </div>
                  </div>

                  <span
                    className={`px-3 py-1 rounded-full text-xs font-extrabold ${
                      selectedCase.advisory.urgency_signal === 'critical'
                        ? 'bg-rose-100 text-rose-800 border border-rose-200'
                        : selectedCase.advisory.urgency_signal === 'elevated'
                        ? 'bg-amber-100 text-amber-800 border border-amber-200'
                        : 'bg-slate-200/80 text-slate-700'
                    }`}
                  >
                    {selectedCase.advisory.urgency_signal === 'critical'
                      ? locale === 'ru'
                        ? 'Срочный сигнал (угроза/давление)'
                        : locale === 'en'
                        ? 'Critical Urgency'
                        : 'Shoshilinch signal (bosim/tahdid)'
                      : selectedCase.advisory.urgency_signal === 'elevated'
                      ? locale === 'ru'
                        ? 'Повышенный приоритет'
                        : locale === 'en'
                        ? 'Elevated Priority'
                        : 'Yuqori ustuvorlik'
                      : locale === 'ru'
                      ? 'Стандартный порядок'
                      : locale === 'en'
                      ? 'Standard'
                      : 'Standart tartib'}
                  </span>
                </div>

                {selectedCase.similar_cases?.length > 0 && (
                  <div className="pt-3 border-t border-[#E3DDD1] space-y-2">
                    <div className="text-[11px] font-extrabold text-[#081A33] flex items-center gap-1.5">
                      <GitBranch className="w-3.5 h-3.5 text-[#0B7A75]" />
                      {locale === 'ru'
                        ? `Обнаружены похожие или связанные обращения (${selectedCase.similar_cases.length}):`
                        : locale === 'en'
                        ? `Similar or related cases detected (${selectedCase.similar_cases.length}):`
                        : `O‘xshash yoki bog‘liq murojaatlar topildi (${selectedCase.similar_cases.length}):`}
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {selectedCase.similar_cases.map((sc: any) => (
                        <button
                          key={sc.id}
                          onClick={() => openCase(sc.id)}
                          className="text-xs px-3 py-1.5 rounded-xl bg-white border border-[#0B7A75]/40 hover:bg-[#0B7A75] hover:text-white font-mono font-bold text-[#081A33] transition cursor-pointer"
                        >
                          {sc.public_number} • {sc.similarity_pct}% (
                          {sc.relation_type === 'potential_duplicate' ? 'Dublikat?' : 'Bog‘liq'})
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Case Description Sheet */}
            <div className="p-5 rounded-2xl bg-[#F9F7F2] border border-[#E3DDD1] text-sm text-[#081A33] leading-relaxed">
              {selectedCase.description}
            </div>

            {/* Identity Vault */}
            {selectedCase.has_identity_vault && has('complaints.view_identity') && (
              <div className="p-4 rounded-2xl border border-amber-300 bg-amber-50/70 space-y-2">
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <span className="text-xs font-extrabold text-amber-950">{t.identityVaultTitle}</span>
                  {!revealedIdentity && (
                    <button
                      onClick={async () => setRevealedIdentity(await api.revealIdentity(selectedCase.id))}
                      className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-[#081A33] text-white text-xs font-bold cursor-pointer"
                    >
                      <Eye className="w-3.5 h-3.5 text-[#5EEAD4]" /> {t.revealIdentityBtn}
                    </button>
                  )}
                </div>
                {revealedIdentity && (
                  <div className="text-xs font-mono font-bold text-[#081A33] bg-white/80 p-2.5 rounded-xl border border-amber-200">
                    {revealedIdentity.identity.full_name} • {revealedIdentity.identity.email}
                  </div>
                )}
              </div>
            )}

            {/* Smart COI-Checked Case Assignment */}
            {has('cases.triage_and_assign') && assignees.length > 0 && (
              <div className="p-5 rounded-2xl border border-[#E3DDD1] bg-[#FCFBF8] space-y-3">
                <div className="text-xs font-extrabold uppercase tracking-wider text-slate-600">
                  {locale === 'ru'
                    ? 'Назначение исполнителя (Умный контроль конфликта интересов)'
                    : locale === 'en'
                    ? 'Assign Caseworker (Smart COI Guard)'
                    : 'Ijrochini biriktirish (Aqlli manfaatlar to‘qnashuvi nazorati)'}
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                  <select
                    value={assigneeId}
                    onChange={(e) => setAssigneeId(e.target.value)}
                    className="rounded-xl border border-[#D8D0C0] bg-white px-3 py-2.5 text-xs font-semibold"
                  >
                    {assignees.map((a) => (
                      <option key={a.id} value={a.id} disabled={a.coi_flag === 'submitter_conflict'}>
                        {a.coi_flag === 'same_department_conflict'
                          ? '⚠️ [COI] '
                          : a.coi_flag === 'submitter_conflict'
                          ? '⛔ '
                          : ''}
                        {a.full_name} ({a.email})
                      </option>
                    ))}
                  </select>
                  <input
                    value={assignReason}
                    onChange={(e) => setAssignReason(e.target.value)}
                    placeholder={
                      locale === 'ru'
                        ? 'Основание назначения...'
                        : locale === 'en'
                        ? 'Assignment justification...'
                        : 'Biriktirish asosi...'
                    }
                    className="rounded-xl border border-[#D8D0C0] bg-white px-3 py-2.5 text-xs"
                  />
                  <button
                    onClick={async () => {
                      try {
                        await api.assignCase(selectedCase.id, {
                          assignee_user_id: assigneeId,
                          coi_checked: coiChecked,
                          coi_notes: coiNotes || null,
                          justification: assignReason,
                        });
                        setAssignReason('');
                        setCoiNotes('');
                        setCoiChecked(false);
                        notify(t.statusUpdatedMsg);
                        await openCase(selectedCase.id);
                      } catch (e: any) {
                        notify(e.message, true);
                      }
                    }}
                    className="px-4 py-2.5 rounded-xl bg-[#0B7A75] hover:bg-[#096561] text-white text-xs font-bold cursor-pointer"
                  >
                    {locale === 'ru' ? 'Назначить' : locale === 'en' ? 'Assign' : 'Biriktirish'}
                  </button>
                </div>

                {selectedAssignee?.coi_flag === 'same_department_conflict' && (
                  <div className="p-3 rounded-xl bg-amber-50 border border-amber-300 space-y-1.5">
                    <div className="text-xs font-bold text-amber-900">
                      ⚠️{' '}
                      {locale === 'ru'
                        ? 'Обнаружено совпадение подразделения исполнителя и объекта жалобы!'
                        : locale === 'en'
                        ? 'Target department matches assignee department!'
                        : 'Ijrochi murojaat qilingan bo‘limda ishlaydi!'}
                    </div>
                    <input
                      value={coiNotes}
                      onChange={(e) => setCoiNotes(e.target.value)}
                      placeholder={
                        locale === 'ru'
                          ? 'Обязательное письменное обоснование отсутствия COI (мин. 10 симв.)...'
                          : 'COI yo‘qligi haqida majburiy izoh (kamida 10 belgi)...'
                      }
                      className="w-full rounded-lg border border-amber-300 bg-white px-3 py-2 text-xs"
                    />
                  </div>
                )}

                <label className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={coiChecked}
                    onChange={(e) => setCoiChecked(e.target.checked)}
                    className="accent-[#081A33]"
                  />
                  <span>
                    {locale === 'ru'
                      ? 'Подтверждаю проверку отсутствия конфликта интересов'
                      : locale === 'en'
                      ? 'I attest that a conflict-of-interest check was completed'
                      : 'Manfaatlar to‘qnashuvi tekshirilganini tasdiqlayman'}
                  </span>
                </label>
              </div>
            )}

            {/* State-Machine Status Transition */}
            {has('cases.update_status') && (
              <div className="pt-3 border-t border-[#ECE7DC]">
                {selectedCase.allowed_next_statuses?.length > 0 ? (
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                    <select
                      value={statusTo}
                      onChange={(e) => setStatusTo(e.target.value)}
                      className="rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3 py-2.5 text-xs font-bold text-[#081A33]"
                    >
                      {selectedCase.allowed_next_statuses.map((s: string) => (
                        <option key={s} value={s}>
                          {tStatus(s, locale)}
                        </option>
                      ))}
                    </select>
                    <input
                      value={statusReason}
                      onChange={(e) => setStatusReason(e.target.value)}
                      placeholder={t.reasonPlaceholder}
                      className="rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3 py-2.5 text-xs"
                    />
                    <button
                      onClick={async () => {
                        try {
                          await api.transitionStatus(selectedCase.id, statusTo, statusReason);
                          setStatusReason('');
                          notify(t.statusUpdatedMsg);
                          await openCase(selectedCase.id);
                        } catch (e: any) {
                          notify(e.message, true);
                        }
                      }}
                      className="px-4 py-2.5 rounded-xl bg-[#081A33] hover:bg-[#102A4C] text-white text-xs font-bold cursor-pointer"
                    >
                      {t.updateStatusBtn}
                    </button>
                  </div>
                ) : (
                  <div className="text-xs font-bold text-slate-500">
                    {locale === 'ru'
                      ? 'Дело находится в финальном статусе.'
                      : locale === 'en'
                      ? 'Case is in a terminal closed state.'
                      : 'Murojaat yakuniy holatda (yopilgan).'}
                  </div>
                )}
              </div>
            )}

            {/* Attachments */}
            <div className="pt-3 border-t border-[#ECE7DC] space-y-2.5">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-500">
                  {locale === 'ru'
                    ? 'Вложения (PDF, PNG, JPG, TXT — с очисткой EXIF)'
                    : locale === 'en'
                    ? 'Attachments (EXIF-scrubbed)'
                    : 'Ilova fayllar (EXIF tozalangan)'}
                </h3>
                <label className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#F5F2EB] hover:bg-[#EAE3D2] border border-[#D8CFC0] text-xs font-bold text-[#081A33] cursor-pointer">
                  <Upload className="w-3.5 h-3.5 text-[#0B7A75]" />
                  <span>
                    {locale === 'ru' ? 'Загрузить файл' : locale === 'en' ? 'Upload File' : 'Fayl yuklash'}
                  </span>
                  <input
                    type="file"
                    className="hidden"
                    onChange={async (e) => {
                      const f = e.target.files?.[0];
                      if (!f) return;
                      try {
                        const res = await api.uploadAttachment(selectedCase.id, f);
                        notify(
                          res.exif_metadata_stripped ? 'File uploaded (EXIF/GPS stripped).' : 'File uploaded.'
                        );
                        await openCase(selectedCase.id);
                      } catch (err: any) {
                        notify(err.message, true);
                      }
                      e.target.value = '';
                    }}
                  />
                </label>
              </div>
              {selectedCase.attachments?.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {selectedCase.attachments.map((att: any) => (
                    <a
                      key={att.id}
                      href={`/api/v1/attachments/${att.id}/download`}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-[#E3DDD1] bg-[#FCFBF8] text-xs font-mono font-semibold text-[#081A33] hover:bg-[#F5F2EB]"
                    >
                      <Download className="w-3.5 h-3.5 text-[#0B7A75]" />
                      {att.filename} ({Math.round(att.size_bytes / 1024) || 1} KB)
                    </a>
                  ))}
                </div>
              )}
            </div>

            {/* Notes & Applicant Messages */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5 pt-3 border-t border-[#ECE7DC]">
              <div className="space-y-2.5">
                <h3 className="text-xs font-extrabold uppercase tracking-wider text-amber-800">
                  {t.internalNotesTitle}
                </h3>
                {selectedCase.internal_notes.map((n: any) => (
                  <div key={n.id} className="p-3 rounded-xl bg-amber-50/80 border border-amber-200 text-xs text-amber-950">
                    {n.body}
                  </div>
                ))}
                <div className="flex gap-2">
                  <input
                    value={noteText}
                    onChange={(e) => setNoteText(e.target.value)}
                    placeholder={t.internalNotePlaceholder}
                    className="flex-1 rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3 py-2 text-xs"
                  />
                  <button
                    onClick={async () => {
                      if (!noteText.trim()) return;
                      await api.addInternalNote(selectedCase.id, noteText);
                      setNoteText('');
                      await openCase(selectedCase.id);
                    }}
                    className="px-3.5 py-2 rounded-xl bg-[#081A33] text-white text-xs font-bold cursor-pointer"
                  >
                    {t.addBtn}
                  </button>
                </div>
              </div>

              <div className="space-y-2.5">
                <h3 className="text-xs font-extrabold uppercase tracking-wider text-[#0B7A75]">
                  {t.applicantMsgsTitle}
                </h3>
                {selectedCase.applicant_messages.map((m: any) => (
                  <div key={m.id} className="p-3 rounded-xl bg-[#F9F7F2] border border-[#E3DDD1] text-xs">
                    <span className="font-bold text-[#081A33]">
                      {m.author_type === 'applicant' ? t.authorApplicant : t.authorStaff}:
                    </span>{' '}
                    {m.body}
                  </div>
                ))}
                <div className="flex gap-2">
                  <input
                    value={msgText}
                    onChange={(e) => setMsgText(e.target.value)}
                    placeholder={t.applicantMsgPlaceholder}
                    className="flex-1 rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3 py-2 text-xs"
                  />
                  <button
                    onClick={async () => {
                      if (!msgText.trim()) return;
                      await api.sendApplicantMessage(selectedCase.id, msgText);
                      setMsgText('');
                      await openCase(selectedCase.id);
                    }}
                    className="px-3.5 py-2 rounded-xl bg-[#0B7A75] text-white text-xs font-bold cursor-pointer"
                  >
                    {t.sendBtn}
                  </button>
                </div>
              </div>
            </div>

            {/* Immutable Status History */}
            <div className="pt-3 border-t border-[#ECE7DC] space-y-2">
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-500">
                {locale === 'ru' ? 'История статусов' : locale === 'en' ? 'Status History' : 'Holatlar tarixi'}
              </h3>
              {selectedCase.status_history.map((h: any) => (
                <div
                  key={h.id}
                  className="text-xs flex justify-between items-center p-2.5 rounded-xl bg-[#F9F7F2] border border-[#ECE7DC]"
                >
                  <span>
                    <strong className="text-[#081A33]">{tStatus(h.to_status, locale)}</strong> — {h.reason}
                  </span>
                  <span className="font-mono text-slate-400">{h.created_at.slice(0, 19).replace('T', ' ')}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* ==================== RISK REGISTER ==================== */}
        {tab === 'risks' && (() => {
          const highCount = risks.filter((r) => r.latest_assessment?.overall_level === 'high').length;
          const otherCount = risks.length - highCount;
          const previewScore = newRisk.probability_score * newRisk.impact_score;
          const previewLevel = previewScore >= 13 ? 'high' : previewScore >= 6 ? 'medium' : 'low';

          return (
            <div className="space-y-5 animate-reveal">
              {/* Summary row */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="paper-card rounded-2xl p-5">
                  <div className="text-xs font-semibold text-slate-500">
                    {locale === 'ru' ? 'Всего рисков в реестре' : locale === 'en' ? 'Total Risks' : 'Reyestrdagi jami xavflar'}
                  </div>
                  <div className="text-3xl font-extrabold text-[#081A33] mt-1 font-mono">{risks.length}</div>
                </div>
                <div className="paper-card rounded-2xl p-5">
                  <div className="text-xs font-semibold text-rose-700">
                    {locale === 'ru' ? 'Высокий риск (13–25)' : locale === 'en' ? 'High Risk (13–25)' : 'Yuqori xavf (13–25)'}
                  </div>
                  <div className="text-3xl font-extrabold text-rose-700 mt-1 font-mono">{highCount}</div>
                </div>
                <div className="paper-card rounded-2xl p-5">
                  <div className="text-xs font-semibold text-[#0B7A75]">
                    {locale === 'ru' ? 'Средний и низкий (1–12)' : locale === 'en' ? 'Medium & Low (1–12)' : 'O‘rta va past (1–12)'}
                  </div>
                  <div className="text-3xl font-extrabold text-[#0B7A75] mt-1 font-mono">{otherCount}</div>
                </div>
              </div>

              {/* Risk Register Main Card */}
              <div className="paper-card rounded-3xl p-6 sm:p-8 space-y-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <h2 className="text-xl font-extrabold text-[#081A33]">{t.risksTitle}</h2>
                    <p className="text-sm text-slate-500 mt-1">
                      {locale === 'ru'
                        ? 'Уязвимые процессы и причины коррупционных рисков, которые контролируются превентивно.'
                        : locale === 'en'
                        ? 'Vulnerable institutional processes and root causes monitored preventively.'
                        : 'Korrupsiya xavfi yuqori bo‘lgan jarayonlar va ularning sabablari oldindan nazorat qilinadi.'}
                    </p>
                  </div>

                  {has('risks.manage') && (
                    <button
                      type="button"
                      onClick={() => setShowAddRisk((v) => !v)}
                      className="px-4 py-2.5 rounded-xl bg-[#081A33] hover:bg-[#102A4C] text-white text-xs font-bold inline-flex items-center gap-1.5 cursor-pointer shrink-0 transition"
                    >
                      {showAddRisk ? <X className="w-4 h-4" /> : <Plus className="w-4 h-4" />}
                      {showAddRisk
                        ? locale === 'ru'
                          ? 'Закрыть форму'
                          : locale === 'en'
                          ? 'Close'
                          : 'Yopish'
                        : locale === 'ru'
                        ? 'Добавить риск'
                        : locale === 'en'
                        ? 'Add Risk'
                        : 'Yangi xavf qo‘shish'}
                    </button>
                  )}
                </div>

                {/* Collapsible Add Risk Form (only for risks.manage) */}
                {has('risks.manage') && showAddRisk && (
                  <div className="p-5 rounded-2xl bg-[#F9F7F2] border border-[#E3DDD1] space-y-4">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
                      <input
                        value={newRisk.process_name}
                        onChange={(e) => setNewRisk({ ...newRisk, process_name: e.target.value })}
                        placeholder={
                          locale === 'ru' ? 'Название процесса' : locale === 'en' ? 'Process name' : 'Jarayon nomi'
                        }
                        className="rounded-xl border border-[#D8D0C0] bg-white px-3.5 py-2.5 text-sm"
                      />
                      <input
                        value={newRisk.risk_category}
                        onChange={(e) => setNewRisk({ ...newRisk, risk_category: e.target.value })}
                        placeholder={
                          locale === 'ru' ? 'Категория риска' : locale === 'en' ? 'Risk category' : 'Xavf toifasi'
                        }
                        className="rounded-xl border border-[#D8D0C0] bg-white px-3.5 py-2.5 text-sm"
                      />
                      <input
                        value={newRisk.description}
                        onChange={(e) => setNewRisk({ ...newRisk, description: e.target.value })}
                        placeholder={
                          locale === 'ru'
                            ? 'Описание риска (минимум 10 символов)'
                            : locale === 'en'
                            ? 'Risk description (min 10 chars)'
                            : 'Xavf tavsifi (kamida 10 belgi)'
                        }
                        className="rounded-xl border border-[#D8D0C0] bg-white px-3.5 py-2.5 text-sm md:col-span-2"
                      />
                      <input
                        value={newRisk.root_cause}
                        onChange={(e) => setNewRisk({ ...newRisk, root_cause: e.target.value })}
                        placeholder={
                          locale === 'ru' ? 'Причина возникновения' : locale === 'en' ? 'Root cause' : 'Kelib chiqish sababi'
                        }
                        className="rounded-xl border border-[#D8D0C0] bg-white px-3.5 py-2.5 text-sm"
                      />
                      <input
                        value={newRisk.potential_impact}
                        onChange={(e) => setNewRisk({ ...newRisk, potential_impact: e.target.value })}
                        placeholder={
                          locale === 'ru' ? 'Возможные последствия' : locale === 'en' ? 'Potential impact' : 'Ehtimoliy oqibati'
                        }
                        className="rounded-xl border border-[#D8D0C0] bg-white px-3.5 py-2.5 text-sm"
                      />
                      <input
                        value={newRisk.rationale}
                        onChange={(e) => setNewRisk({ ...newRisk, rationale: e.target.value })}
                        placeholder={
                          locale === 'ru'
                            ? 'Обоснование оценки'
                            : locale === 'en'
                            ? 'Assessment rationale'
                            : 'Baholash asosi'
                        }
                        className="rounded-xl border border-[#D8D0C0] bg-white px-3.5 py-2.5 text-sm md:col-span-2"
                      />
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-4 pt-1">
                      <div className="flex flex-wrap items-center gap-5 text-xs">
                        <div className="flex items-center gap-1.5">
                          <span className="font-bold text-slate-600">
                            {locale === 'ru' ? 'Вероятность:' : locale === 'en' ? 'Probability:' : 'Ehtimollik:'}
                          </span>
                          {[1, 2, 3, 4, 5].map((n) => (
                            <button
                              key={n}
                              type="button"
                              onClick={() => setNewRisk({ ...newRisk, probability_score: n })}
                              className={`w-8 h-8 rounded-lg font-mono font-bold transition cursor-pointer ${
                                newRisk.probability_score === n
                                  ? 'bg-[#081A33] text-white'
                                  : 'bg-white border border-[#D8D0C0] text-slate-700 hover:bg-[#EFECE4]'
                              }`}
                            >
                              {n}
                            </button>
                          ))}
                        </div>

                        <div className="flex items-center gap-1.5">
                          <span className="font-bold text-slate-600">
                            {locale === 'ru' ? 'Влияние:' : locale === 'en' ? 'Impact:' : 'Ta’sir:'}
                          </span>
                          {[1, 2, 3, 4, 5].map((n) => (
                            <button
                              key={n}
                              type="button"
                              onClick={() => setNewRisk({ ...newRisk, impact_score: n })}
                              className={`w-8 h-8 rounded-lg font-mono font-bold transition cursor-pointer ${
                                newRisk.impact_score === n
                                  ? 'bg-[#081A33] text-white'
                                  : 'bg-white border border-[#D8D0C0] text-slate-700 hover:bg-[#EFECE4]'
                              }`}
                            >
                              {n}
                            </button>
                          ))}
                        </div>

                        <span
                          className={`px-3 py-1.5 rounded-full text-xs font-extrabold ${
                            previewLevel === 'high'
                              ? 'bg-rose-100 text-rose-800'
                              : previewLevel === 'medium'
                              ? 'bg-amber-100 text-amber-800'
                              : 'bg-emerald-100 text-emerald-800'
                          }`}
                        >
                          {tRiskLevel(previewLevel, locale)} • {previewScore}/25
                        </span>
                      </div>

                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            await api.createRisk({ ...newRisk, department_id: newRisk.department_id || null });
                            setNewRisk({
                              department_id: '',
                              process_name: '',
                              risk_category: '',
                              description: '',
                              root_cause: '',
                              potential_impact: '',
                              probability_score: 3,
                              impact_score: 3,
                              rationale: '',
                            });
                            setShowAddRisk(false);
                            notify(
                              locale === 'ru'
                                ? 'Риск добавлен в реестр.'
                                : locale === 'en'
                                ? 'Risk added to register.'
                                : 'Xavf reyestrga qo‘shildi.'
                            );
                            setRisks(await api.listRisks());
                          } catch (e: any) {
                            notify(e.message, true);
                          }
                        }}
                        className="px-5 py-2.5 rounded-xl bg-[#0B7A75] hover:bg-[#096661] text-white text-xs font-bold cursor-pointer transition"
                      >
                        {t.addBtn}
                      </button>
                    </div>
                  </div>
                )}

                {/* Risk Cards */}
                {risks.length === 0 ? (
                  <div className="p-8 rounded-2xl border border-dashed border-[#D8D0C0] text-center text-sm text-slate-500">
                    {locale === 'ru'
                      ? 'В реестре пока нет записей.'
                      : locale === 'en'
                      ? 'No risks recorded yet.'
                      : 'Reyestrda hozircha yozuvlar yo‘q.'}
                  </div>
                ) : (
                  <div className="space-y-3.5">
                    {risks.map((r) => (
                      <div
                        key={r.id}
                        className="p-5 rounded-2xl border border-[#E3DDD1] bg-[#FCFBF8] space-y-3"
                      >
                        <div className="flex flex-wrap items-start justify-between gap-4">
                          <div className="space-y-1 max-w-3xl">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="font-extrabold text-base text-[#081A33]">{r.process_name}</span>
                              {r.risk_category && (
                                <span className="px-2.5 py-0.5 rounded-full bg-[#EFECE4] text-slate-700 text-xs font-semibold">
                                  {r.risk_category}
                                </span>
                              )}
                            </div>
                            <p className="text-sm text-slate-600 leading-relaxed">{r.description}</p>
                          </div>

                          {r.latest_assessment && (
                            <div className="text-right shrink-0">
                              <span
                                className={`inline-block px-3.5 py-1.5 rounded-full text-xs font-extrabold ${
                                  r.latest_assessment.overall_level === 'high'
                                    ? 'bg-rose-100 text-rose-800'
                                    : r.latest_assessment.overall_level === 'medium'
                                    ? 'bg-amber-100 text-amber-800'
                                    : 'bg-emerald-100 text-emerald-800'
                                }`}
                              >
                                {tRiskLevel(r.latest_assessment.overall_level, locale)} • {r.latest_assessment.total_score}/25
                              </span>
                              <div className="text-[11px] font-mono text-slate-500 mt-1">
                                {locale === 'ru'
                                  ? `Вероятность ${r.latest_assessment.probability_score} × Влияние ${r.latest_assessment.impact_score}`
                                  : locale === 'en'
                                  ? `Prob ${r.latest_assessment.probability_score} × Impact ${r.latest_assessment.impact_score}`
                                  : `Ehtimol ${r.latest_assessment.probability_score} × Ta’sir ${r.latest_assessment.impact_score}`}
                              </div>
                            </div>
                          )}
                        </div>

                        {(r.root_cause || r.potential_impact) && (
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-3 border-t border-[#ECE7DC] text-xs">
                            {r.root_cause && (
                              <div className="bg-white rounded-xl p-3 border border-[#ECE7DC]">
                                <span className="font-bold text-slate-500 block mb-0.5">
                                  {locale === 'ru' ? 'Причина' : locale === 'en' ? 'Root cause' : 'Sababi'}
                                </span>
                                <span className="text-[#081A33] leading-relaxed">{r.root_cause}</span>
                              </div>
                            )}
                            {r.potential_impact && (
                              <div className="bg-white rounded-xl p-3 border border-[#ECE7DC]">
                                <span className="font-bold text-slate-500 block mb-0.5">
                                  {locale === 'ru' ? 'Последствие' : locale === 'en' ? 'Potential impact' : 'Oqibati'}
                                </span>
                                <span className="text-[#081A33] leading-relaxed">{r.potential_impact}</span>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })()}

        {/* ==================== ACTION PLANS ==================== */}
        {tab === 'plans' && (
          <div className="paper-card rounded-3xl p-6 sm:p-8 space-y-5 animate-reveal">
            <div>
              <span className="font-editorial italic text-lg text-[#9A651E]">
                {locale === 'ru' ? 'Превентивные меры' : locale === 'en' ? 'Preventive Roadmap' : 'Profilaktik chora-tadbirlar'}
              </span>
              <h2 className="text-xl font-extrabold text-[#081A33]">{t.plansTitle}</h2>
            </div>

            {plans.map((p) => (
              <div key={p.id} className="p-5 rounded-2xl border border-[#E3DDD1] bg-[#FCFBF8] space-y-3">
                <div className="font-extrabold text-sm text-[#081A33]">
                  {p.title} <span className="font-mono text-xs text-[#0B7A75]">({p.period_label})</span>
                </div>
                {p.measures.map((m: any) => (
                  <div
                    key={m.id}
                    className="text-xs flex items-center justify-between gap-3 p-3 rounded-xl bg-white border border-[#ECE7DC]"
                  >
                    <span className="font-medium text-[#081A33]">{m.title}</span>
                    {has('action_plans.manage') ? (
                      <select
                        value={m.status}
                        onChange={async (e) => {
                          await api.updateMeasure(m.id, e.target.value);
                          notify(t.statusUpdatedMsg);
                          setPlans(await api.listActionPlans());
                        }}
                        className="rounded-lg border border-[#D8D0C0] bg-[#F5F2EB] px-2.5 py-1.5 text-xs font-bold text-[#081A33]"
                      >
                        {['planned', 'in_progress', 'completed', 'overdue'].map((st) => (
                          <option key={st} value={st}>
                            {tStatus(st, locale)}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <span className="font-bold text-[#0B7A75]">{tStatus(m.status, locale)}</span>
                    )}
                  </div>
                ))}
              </div>
            ))}
          </div>
        )}

        {/* ==================== MANAGEMENT ANALYTICS + SYSTEMIC HOTSPOT RADAR ==================== */}
        {tab === 'analytics' && analytics && (
          <div className="space-y-6 animate-reveal">
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="paper-card rounded-3xl p-5 border-t-4 border-t-[#081A33]">
                <div className="text-xs font-semibold text-slate-500">{t.kpiTotalCases}</div>
                <div className="text-3xl font-extrabold font-mono text-[#081A33] mt-1.5">
                  {analytics.total_complaints}
                </div>
              </div>
              <div className="paper-card rounded-3xl p-5 border-t-4 border-t-[#C6862E]">
                <div className="text-xs font-semibold text-slate-500">{t.kpiOpenOverdue}</div>
                <div className="text-3xl font-extrabold font-mono text-[#9A651E] mt-1.5">
                  {analytics.open_complaints} <span className="text-base">({analytics.overdue_pct}%)</span>
                </div>
              </div>
              <div className="paper-card rounded-3xl p-5 border-t-4 border-t-rose-600">
                <div className="text-xs font-semibold text-slate-500">{t.kpiHighRisks}</div>
                <div className="text-3xl font-extrabold font-mono text-rose-700 mt-1.5">
                  {analytics.risk_summary.high_risks}
                </div>
              </div>
              <div className="paper-card rounded-3xl p-5 border-t-4 border-t-[#0B7A75]">
                <div className="text-xs font-semibold text-slate-500">{t.kpiPlanCompletion}</div>
                <div className="text-3xl font-extrabold font-mono text-[#0B7A75] mt-1.5">
                  {analytics.action_plan_summary.completion_pct}%
                </div>
              </div>
            </div>

            {/* Smart Systemic Process Hotspots */}
            <div className="paper-card rounded-3xl p-6 sm:p-8 space-y-4">
              <div className="flex items-center gap-3">
                <div className="relative w-10 h-10 rounded-2xl bg-amber-100 text-amber-700 flex items-center justify-center">
                  <Flame className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-lg font-extrabold text-[#081A33]">
                    {locale === 'ru'
                      ? 'Радар системных процессных сигналов (за 30 дней)'
                      : locale === 'en'
                      ? 'Systemic Process Hotspot Radar (30-Day Window)'
                      : 'Tizimli jarayon signallari radari (30 kunlik)'}
                  </h3>
                  <p className="text-xs text-slate-500">
                    {locale === 'ru'
                      ? 'Автоматически выявляет повторяющиеся сигналы по процессам/подразделениям для превентивного внесения в Реестр рисков.'
                      : locale === 'en'
                      ? 'Automatically correlates recurring process complaints with the Risk Register.'
                      : 'Bir bo‘lim va toifada takrorlanayotgan murojaatlarni Xavflar reyestri bilan bog‘laydi.'}
                  </p>
                </div>
              </div>

              {!analytics.systemic_hotspots?.length ? (
                <p className="text-sm text-slate-500 bg-[#F9F7F2] p-4 rounded-2xl border border-[#ECE7DC]">
                  {locale === 'ru'
                    ? 'Повторяющихся кластеров (2+ обращений в одном подразделении) пока нет.'
                    : locale === 'en'
                    ? 'No recurring department/category clusters (2+ reports) detected yet.'
                    : 'Hozircha bitta bo‘limda takrorlangan (2+ murojaat) klasterlar yo‘q.'}
                </p>
              ) : (
                <div className="space-y-3">
                  {analytics.systemic_hotspots.map((hs: any, idx: number) => {
                    const dName =
                      locale === 'ru'
                        ? hs.department_name_ru
                        : locale === 'en'
                        ? hs.department_name_en
                        : hs.department_name_uz;
                    const cName =
                      locale === 'ru'
                        ? hs.category_name_ru
                        : locale === 'en'
                        ? hs.category_name_en
                        : hs.category_name_uz;
                    return (
                      <div
                        key={idx}
                        className="p-4 rounded-2xl border border-amber-200 bg-amber-50/60 flex flex-wrap items-center justify-between gap-3"
                      >
                        <div>
                          <div className="font-extrabold text-sm text-[#081A33]">
                            {dName} — {cName}
                          </div>
                          <div className="text-xs text-slate-600 mt-0.5">
                            <strong>{hs.recent_count}</strong>{' '}
                            {locale === 'ru' ? 'обращений за 30 дней' : 'ta murojaat (30 kunda)'} •{' '}
                            {hs.linked_in_risk_register
                              ? locale === 'ru'
                                ? '✓ Уже в Реестре рисков'
                                : '✓ Xavflar reyestrida mavjud'
                              : locale === 'ru'
                              ? '⚠️ Нет активного риска в реестре'
                              : '⚠️ Reyestrga kiritilmagan'}
                          </div>
                        </div>
                        {has('risks.manage') && !hs.linked_in_risk_register && (
                          <button
                            onClick={() => {
                              setNewRisk({
                                department_id: hs.department_id,
                                process_name: `${dName}: ${cName}`,
                                risk_category: cName,
                                description: `30 kun ichida ${hs.recent_count} ta takroriy signal asosida yaratilgan jarayon xavfi.`,
                                root_cause: 'Ichki nazorat va profilaktika talab etiladi',
                                potential_impact: 'Tizimli qoidabuzarlik xavfi',
                                probability_score: 4,
                                impact_score: 4,
                                rationale: `Hotspot radar (${hs.recent_count} cases)`,
                              });
                              setTab('risks');
                            }}
                            className="px-3.5 py-2 rounded-xl bg-[#081A33] hover:bg-[#102A4C] text-white text-xs font-bold cursor-pointer"
                          >
                            {locale === 'ru' ? 'Внести в Реестр рисков →' : 'Xavflar reyestriga kiritish →'}
                          </button>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        )}

        {/* ==================== SYSTEM ADMIN ==================== */}
        {tab === 'admin' && (
          <div className="space-y-5 animate-reveal">
            <div className="paper-card rounded-3xl p-6 space-y-4">
              <div className="text-sm font-extrabold text-[#081A33] flex items-center gap-2">
                <UserPlus className="w-4 h-4 text-[#0B7A75]" />
                {locale === 'ru'
                  ? 'Создать пользователя'
                  : locale === 'en'
                  ? 'Provision User'
                  : 'Yangi foydalanuvchi yaratish'}
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-4 gap-2.5 text-xs">
                <input
                  value={newUser.full_name}
                  onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })}
                  placeholder={locale === 'ru' ? 'Ф.И.О.' : locale === 'en' ? 'Full name' : 'F.I.Sh.'}
                  className="rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3 py-2.5"
                />
                <input
                  value={newUser.email}
                  onChange={(e) => setNewUser({ ...newUser, email: e.target.value })}
                  placeholder="Email"
                  className="rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3 py-2.5"
                />
                <input
                  type="password"
                  value={newUser.password}
                  onChange={(e) => setNewUser({ ...newUser, password: e.target.value })}
                  placeholder={
                    locale === 'ru'
                      ? 'Пароль (мин. 12 символов)'
                      : locale === 'en'
                      ? 'Password (min 12 chars)'
                      : 'Parol (kamida 12 belgi)'
                  }
                  className="rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3 py-2.5"
                />
                <select
                  value={newUser.role_code}
                  onChange={(e) => setNewUser({ ...newUser, role_code: e.target.value })}
                  className="rounded-xl border border-[#D8D0C0] bg-[#FCFBF8] px-3 py-2.5 font-semibold"
                >
                  {[
                    'student',
                    'employee',
                    'caseworker',
                    'anticorruption_unit',
                    'management',
                    'admin',
                    'auditor',
                  ].map((rc) => (
                    <option key={rc} value={rc}>
                      {tRole(rc, locale)}
                    </option>
                  ))}
                </select>
              </div>
              <button
                onClick={async () => {
                  try {
                    const res = await api.adminCreateUser({
                      full_name: newUser.full_name,
                      email: newUser.email,
                      password: newUser.password,
                      role_codes: [newUser.role_code],
                    });
                    if (res.mfa_enrollment_secret_once) {
                      setProvisionedMfaSecret({ email: res.email, secret: res.mfa_enrollment_secret_once });
                    } else {
                      setProvisionedMfaSecret(null);
                    }
                    setNewUser({ full_name: '', email: '', password: '', role_code: 'caseworker' });
                    notify('User created & audited.');
                    setAdminUsers(await api.adminListUsers());
                  } catch (e: any) {
                    notify(e.message, true);
                  }
                }}
                className="px-5 py-2.5 rounded-xl bg-[#081A33] text-white text-xs font-bold cursor-pointer"
              >
                {t.addBtn}
              </button>

              {provisionedMfaSecret && (
                <div className="p-4 rounded-2xl bg-amber-50 border border-amber-300 text-xs space-y-1">
                  <div className="font-bold text-amber-950">
                    🔑 Одноразовый TOTP MFA ключ для {provisionedMfaSecret.email}:
                  </div>
                  <div className="font-mono font-extrabold text-sm text-[#081A33]">
                    {provisionedMfaSecret.secret}
                  </div>
                </div>
              )}
            </div>

            <div className="paper-card rounded-3xl p-6 sm:p-8 space-y-4">
              <div>
                <h2 className="text-xl font-extrabold text-[#081A33]">{t.adminUsersTitle}</h2>
                <p className="text-xs text-slate-500 mt-0.5">{t.adminIsolationNote}</p>
              </div>
              <div className="divide-y divide-[#F1EDE4] text-sm">
                {adminUsers.map((u) => (
                  <div key={u.id} className="py-3 flex items-center justify-between">
                    <div>
                      <div className="font-bold text-[#081A33]">{u.full_name}</div>
                      <div className="text-xs font-mono text-slate-500">{u.email}</div>
                    </div>
                    <div className="flex gap-1.5">
                      {u.roles.map((r: string) => (
                        <span
                          key={r}
                          className="text-xs px-2.5 py-1 rounded-full bg-[#F5F2EB] border border-[#E3DDD1] font-bold text-[#081A33]"
                        >
                          {tRole(r, locale)}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="paper-card rounded-3xl p-6">
                <h3 className="text-sm font-extrabold text-[#081A33] mb-3">
                  Bo‘limlar / Departments ({adminDepts.length})
                </h3>
                <div className="space-y-2 text-xs">
                  {adminDepts.map((d) => (
                    <div key={d.id} className="p-2.5 rounded-xl bg-[#F9F7F2] border border-[#ECE7DC] flex justify-between">
                      <span className="font-medium">{locale === 'ru' ? d.name_ru : locale === 'en' ? d.name_en : d.name_uz}</span>
                      <span className="font-mono text-slate-500">{d.code}</span>
                    </div>
                  ))}
                </div>
              </div>
              <div className="paper-card rounded-3xl p-6">
                <h3 className="text-sm font-extrabold text-[#081A33] mb-3">
                  Toifalar / Categories ({adminCats.length})
                </h3>
                <div className="space-y-2 text-xs">
                  {adminCats.map((c) => (
                    <div key={c.id} className="p-2.5 rounded-xl bg-[#F9F7F2] border border-[#ECE7DC] flex justify-between">
                      <span className="font-medium">{locale === 'ru' ? c.name_ru : locale === 'en' ? c.name_en : c.name_uz}</span>
                      <span className="font-mono text-[#0B7A75] font-bold">SLA: {c.default_sla_days}d</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ==================== AUDITOR ==================== */}
        {tab === 'audit' && (
          <div className="space-y-5 animate-reveal">
            {chainStatus && (
              <div
                className={`p-5 rounded-3xl border flex flex-wrap items-center justify-between gap-3 ${
                  chainStatus.intact
                    ? 'bg-emerald-50/90 border-emerald-300 text-emerald-950'
                    : 'bg-rose-50 border-rose-300 text-rose-900'
                }`}
              >
                <div className="flex items-center gap-2.5 font-extrabold text-sm">
                  {chainStatus.intact ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-700" />
                  ) : (
                    <AlertTriangle className="w-5 h-5" />
                  )}
                  <span>
                    {chainStatus.intact
                      ? `${t.auditChainOk} (${chainStatus.checked_entries} ${t.auditEntriesUnit})`
                      : t.auditChainBroken}
                  </span>
                </div>
                <a
                  href="/api/v1/audit/export"
                  className="px-4 py-2 rounded-xl bg-[#081A33] text-white text-xs font-bold"
                >
                  {t.exportCsvBtn}
                </a>
              </div>
            )}

            <div className="paper-card rounded-3xl p-6 sm:p-8">
              <h2 className="text-xl font-extrabold text-[#081A33] mb-4">{t.auditLogsTitle}</h2>
              <div className="space-y-2 text-xs font-mono">
                {auditLogs.map((a) => (
                  <div
                    key={a.id}
                    className="p-3 rounded-xl bg-[#F9F7F2] border border-[#ECE7DC] flex items-center justify-between gap-4"
                  >
                    <div className="flex items-center gap-2 min-w-0">
                      <Link2 className="w-3.5 h-3.5 text-[#0B7A75] shrink-0" />
                      <span className="truncate">
                        <strong className="text-[#081A33]">
                          #{a.id} [{a.outcome}]
                        </strong>{' '}
                        {a.action} ({a.object_type}) • {tRole(a.actor_role, locale)}
                      </span>
                    </div>
                    <span className="text-slate-500 shrink-0">{a.entry_hash}…</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* ==================== NOTIFICATIONS ==================== */}
        {tab === 'notifications' && (
          <div className="paper-card rounded-3xl p-6 sm:p-8 animate-reveal">
            <h2 className="text-xl font-extrabold text-[#081A33] mb-4">{t.notificationsTitle}</h2>
            {notifications.length === 0 ? (
              <p className="text-sm text-slate-500">{t.noNotifications}</p>
            ) : (
              <div className="space-y-2.5">
                {notifications.map((n) => (
                  <div
                    key={n.id}
                    className="p-3.5 rounded-2xl bg-[#F9F7F2] border border-[#ECE7DC] text-sm flex items-center justify-between gap-3"
                  >
                    <span className="font-semibold text-[#081A33]">{formatNotifTitle(n)}</span>
                    <span className="text-xs text-slate-500 font-mono shrink-0">
                      {n.created_at.slice(0, 16).replace('T', ' ')}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
