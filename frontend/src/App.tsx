import { useEffect, useState } from 'react';
import {
  LogOut,
  Lock,
  ArrowUpRight,
  ShieldCheck,
  Menu,
  X,
  Shield,
  FileText,
  Search,
  BarChart3,
  HelpCircle,
} from 'lucide-react';
import { api, type PortalMeta, type UserProfile } from './api/client';
import { type Locale, UI_TEXT } from './i18n/translations';
import PublicPortal, { type PublicTab } from './components/PublicPortal';
import LoginView from './components/LoginView';
import WorkspaceApp from './components/WorkspaceApp';
import { BuxduCrestEmblem } from './components/ArtShapes';

export default function App() {
  const [locale, setLocale] = useState<Locale>('uz');
  const [orgSlug, setOrgSlug] = useState<string>('buxdu');
  const [meta, setMeta] = useState<PortalMeta | null>(null);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [publicTab, setPublicTab] = useState<PublicTab>('home');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const initialView = (): 'public' | 'login' | 'workspace' => {
    const h = window.location.hash.replace('#', '');
    if (h === 'workspace' || h === 'login') return h;
    return 'public';
  };
  const [view, setViewState] = useState<'public' | 'login' | 'workspace'>(initialView);
  const setView = (next: 'public' | 'login' | 'workspace') => {
    window.location.hash = next;
    setViewState(next);
    setMobileMenuOpen(false);
  };
  const [loadError, setLoadError] = useState('');

  const t = UI_TEXT[locale];
  const shellMaxWidth = view === 'workspace' ? 'max-w-[1760px]' : 'max-w-[1480px]';

  const navLinks: Array<{ id: PublicTab; label: string; icon: any }> = [
    { id: 'home', label: t.navHome, icon: Shield },
    { id: 'submit', label: t.navSubmit, icon: FileText },
    { id: 'track', label: t.navTrack, icon: Search },
    { id: 'stats', label: t.navStats, icon: BarChart3 },
    { id: 'info', label: t.navInfo, icon: HelpCircle },
  ];

  const refreshSession = async () => {
    try {
      const res = await api.getSession();
      setUser(res.authenticated ? res.user : null);
    } catch {
      setUser(null);
    }
  };

  useEffect(() => {
    const onHash = () => {
      const h = window.location.hash.replace('#', '');
      if (h === 'workspace' || h === 'login' || h === 'public') setViewState(h);
    };
    window.addEventListener('hashchange', onHash);
    refreshSession();
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  useEffect(() => {
    setLoadError('');
    api.getPortalMeta(orgSlug).then(setMeta).catch((e) => setLoadError(e.message));
  }, [orgSlug]);

  const handleLogout = async () => {
    await api.logout().catch(() => {});
    setUser(null);
    setView('public');
  };

  const openPublicTab = (nextTab: PublicTab) => {
    setPublicTab(nextTab);
    if (view !== 'public') setView('public');
    setMobileMenuOpen(false);
  };

  return (
    <div className="min-h-screen flex flex-col bg-civic-canvas">
      {meta && meta.environment !== 'production' && (
        <div className="bg-[#162B47] border-b border-[#C6862E]/35 text-[#F6D7A7] text-xs font-medium text-center py-1.5 px-4">
          {t.devBanner}
        </div>
      )}

      {/* Clean Institutional Header with Fixed 3-Column Desktop Grid (Zero Shift on Language Switch!) */}
      <header className="sticky top-0 z-40 bg-[#081A33]/98 backdrop-blur text-white border-b border-[#1A3354]">
        <div className={`${shellMaxWidth} w-full mx-auto px-4 sm:px-6 lg:px-10 h-[62px] sm:h-[72px] flex lg:grid lg:grid-cols-[240px_1fr_300px] items-center justify-between gap-3`}>
          {/* Brand: ACP */}
          <button
            onClick={() => openPublicTab('home')}
            className="flex items-center gap-3 text-left shrink-0 cursor-pointer"
          >
            <BuxduCrestEmblem className="w-10 h-10 shrink-0" />
            <div>
              <div className="font-extrabold text-lg leading-tight tracking-tight text-white">ACP</div>
              <div className="text-xs text-slate-300 hidden sm:block">Anti-Corruption Platform</div>
            </div>
          </button>

          {/* Desktop Navigation Links — Centered in Fixed Column */}
          <nav className="hidden lg:flex items-center justify-center gap-1">
            {navLinks.map((item) => {
              const active = view === 'public' && publicTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => openPublicTab(item.id)}
                  className={`px-3.5 py-2 rounded-xl text-sm font-semibold whitespace-nowrap transition cursor-pointer ${
                    active
                      ? 'bg-white/15 text-white'
                      : 'text-slate-300 hover:text-white hover:bg-white/[0.07]'
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>

          {/* Right Controls + Mobile Burger — Right-Aligned with Fixed Button Width */}
          <div className="flex items-center justify-end gap-2.5">
            <div className="flex rounded-full bg-white/10 p-1 text-xs font-bold border border-white/10 shrink-0">
              {(['uz', 'ru', 'en'] as Locale[]).map((l) => (
                <button
                  key={l}
                  onClick={() => setLocale(l)}
                  className={`w-9 py-1 rounded-full uppercase text-center transition cursor-pointer ${
                    locale === l
                      ? 'bg-[#F5F2EB] text-[#081A33]'
                      : 'text-slate-300 hover:text-white'
                  }`}
                >
                  {l}
                </button>
              ))}
            </div>

            {/* Desktop Auth Buttons (Fixed min-w so UZ/RU/EN never shifts!) */}
            <div className="hidden md:flex items-center gap-2 shrink-0">
              {user ? (
                <>
                  <button
                    onClick={() => setView(view === 'workspace' ? 'public' : 'workspace')}
                    className="min-w-[126px] inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-full bg-[#0B7A75] hover:bg-[#096561] text-white text-sm font-semibold whitespace-nowrap transition cursor-pointer"
                  >
                    <span>{view === 'workspace' ? t.navHome : t.workspace}</span>
                    <ArrowUpRight className="w-4 h-4 shrink-0" />
                  </button>
                  <button
                    onClick={handleLogout}
                    className="p-2.5 rounded-full bg-white/10 hover:bg-rose-500/20 border border-white/10 transition cursor-pointer shrink-0"
                    title={t.signOut}
                  >
                    <LogOut className="w-4 h-4" />
                  </button>
                </>
              ) : (
                <button
                  onClick={() => setView('login')}
                  className="min-w-[116px] inline-flex items-center justify-center gap-2 px-4 py-2 rounded-full bg-[#F5F2EB] text-[#081A33] hover:bg-white text-sm font-bold whitespace-nowrap transition cursor-pointer"
                >
                  <Lock className="w-4 h-4 text-[#0B7A75] shrink-0" />
                  <span>{t.signIn}</span>
                </button>
              )}
            </div>

            {/* Clean Mobile / Tablet Burger Button */}
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label="Toggle navigation menu"
              className="lg:hidden p-2.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-white transition cursor-pointer"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Slide-Down Drawer */}
        {mobileMenuOpen && (
          <div className="lg:hidden border-t border-white/10 bg-[#0B2242] px-4 py-4 space-y-2 shadow-xl">
            {navLinks.map((item) => {
              const Icon = item.icon;
              const active = view === 'public' && publicTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => openPublicTab(item.id)}
                  className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold transition cursor-pointer ${
                    active
                      ? 'bg-[#0B7A75] text-white'
                      : 'text-slate-200 hover:bg-white/10'
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span>{item.label}</span>
                </button>
              );
            })}

            <div className="pt-3 mt-2 border-t border-white/10 flex flex-col gap-2">
              {user ? (
                <>
                  <button
                    onClick={() => setView(view === 'workspace' ? 'public' : 'workspace')}
                    className="w-full py-3 px-4 rounded-xl bg-[#0B7A75] text-white text-sm font-bold flex items-center justify-center gap-2 cursor-pointer"
                  >
                    <span>{view === 'workspace' ? t.navHome : t.workspace}</span>
                    <ArrowUpRight className="w-4 h-4" />
                  </button>
                  <button
                    onClick={handleLogout}
                    className="w-full py-2.5 px-4 rounded-xl bg-white/10 text-rose-200 text-sm font-semibold flex items-center justify-center gap-2 cursor-pointer"
                  >
                    <LogOut className="w-4 h-4" />
                    <span>{t.signOut}</span>
                  </button>
                </>
              ) : (
                <button
                  onClick={() => setView('login')}
                  className="w-full py-3 px-4 rounded-xl bg-[#F5F2EB] text-[#081A33] text-sm font-bold flex items-center justify-center gap-2 cursor-pointer"
                >
                  <Lock className="w-4 h-4 text-[#0B7A75]" />
                  <span>{t.signIn}</span>
                </button>
              )}
            </div>
          </div>
        )}
      </header>

      <div className="flex-1 flex flex-col">
        {loadError && (
          <div className="max-w-3xl mx-auto mt-8 p-4 rounded-2xl bg-rose-50 border border-rose-200 text-sm text-rose-800">
            Backend connection error: {loadError}
          </div>
        )}
        {!meta && !loadError && (
          <div className="max-w-3xl mx-auto mt-16 text-center text-sm text-slate-500 font-medium">
            Loading ACP…
          </div>
        )}
        {meta && view === 'public' && (
          <PublicPortal
            meta={meta}
            tab={publicTab}
            onChangeTab={setPublicTab}
            orgSlug={orgSlug}
            onSelectOrgSlug={setOrgSlug}
            locale={locale}
            user={user}
            onOpenLogin={() => setView('login')}
            onOpenWorkspace={() => setView('workspace')}
          />
        )}
        {meta && view === 'login' && (
          <LoginView
            locale={locale}
            environment={meta.environment}
            onSuccess={async () => {
              await refreshSession();
              setView('workspace');
            }}
            onCancel={() => setView('public')}
          />
        )}
        {meta && view === 'workspace' && user && (
          <WorkspaceApp user={user} locale={locale} onBackToPortal={() => setView('public')} />
        )}
      </div>

      <footer className="mt-auto border-t border-[#E3DDD1] bg-white/60 py-5">
        <div className={`${shellMaxWidth} mx-auto px-4 sm:px-6 lg:px-10 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-600`}>
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-[#0B7A75]" />
            <span className="font-semibold text-[#081A33]">ACP · Anti-Corruption Platform</span>
          </div>
          <span className="text-slate-500">
            {locale === 'ru'
              ? 'Защищённый канал обращений и профилактики рисков'
              : locale === 'en'
              ? 'Protected reporting and risk prevention portal'
              : 'Himoyalangan murojaat va profilaktika portali'}
          </span>
        </div>
      </footer>
    </div>
  );
}
