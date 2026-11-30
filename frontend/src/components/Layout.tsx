import { useState, type ReactNode } from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  BookOpenCheck,
  CheckSquare,
  Database,
  LayoutDashboard,
  Lightbulb,
  MapPin,
  Menu,
  Radar,
  ShieldCheck,
  X,
} from 'lucide-react';
import type { PageId } from '../types';
import { DataDisclaimer } from './DataDisclaimer';

interface NavItem {
  id: PageId;
  label: string;
  icon: ReactNode;
  group: 'Intelligence' | 'Action & Tracking' | 'Data & Governance';
}

const NAV_ITEMS: NavItem[] = [
  { id: 'dashboard', label: 'Executive Dashboard', icon: <LayoutDashboard className="h-4 w-4" />, group: 'Intelligence' },
  { id: 'radar', label: 'Repeat Pattern Radar', icon: <Radar className="h-4 w-4" />, group: 'Intelligence' },
  { id: 'root-causes', label: 'Root Cause Explorer', icon: <Activity className="h-4 w-4" />, group: 'Intelligence' },
  { id: 'geography', label: 'Geographic Intelligence', icon: <MapPin className="h-4 w-4" />, group: 'Intelligence' },
  { id: 'recommendations', label: 'Prevention Recommendations', icon: <Lightbulb className="h-4 w-4" />, group: 'Action & Tracking' },
  { id: 'interventions', label: 'Intervention Tracker', icon: <CheckSquare className="h-4 w-4" />, group: 'Action & Tracking' },
  { id: 'warnings', label: 'Early Warning Centre', icon: <AlertTriangle className="h-4 w-4" />, group: 'Action & Tracking' },
  { id: 'datasets', label: 'Dataset Management', icon: <Database className="h-4 w-4" />, group: 'Data & Governance' },
  { id: 'reports', label: 'Reports & Analytics', icon: <BarChart3 className="h-4 w-4" />, group: 'Data & Governance' },
  { id: 'methodology', label: 'Methodology & Audit Log', icon: <BookOpenCheck className="h-4 w-4" />, group: 'Data & Governance' },
];

interface LayoutProps {
  activePage: PageId;
  onNavigate: (page: PageId) => void;
  activeDatasetName?: string;
  activeWarningsCount?: number;
  children: ReactNode;
}

export function Layout({
  activePage,
  onNavigate,
  activeDatasetName,
  activeWarningsCount = 0,
  children,
}: LayoutProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const groups: Array<NavItem['group']> = ['Intelligence', 'Action & Tracking', 'Data & Governance'];
  const activeItem = NAV_ITEMS.find((n) => n.id === activePage);

  const renderNav = () => (
    <nav aria-label="Primary Sidebar Navigation" className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
      {groups.map((grp) => (
        <div key={grp}>
          <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">{grp}</p>
          <ul className="mt-1.5 space-y-1">
            {NAV_ITEMS.filter((n) => n.group === grp).map((item) => {
              const selected = item.id === activePage;
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => {
                      onNavigate(item.id);
                      setMobileOpen(false);
                    }}
                    aria-current={selected ? 'page' : undefined}
                    className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm font-medium transition ${
                      selected
                        ? 'bg-teal-600 text-white shadow-sm'
                        : 'text-slate-200 hover:bg-slate-800/80 hover:text-white'
                    }`}
                  >
                    <span className="flex items-center gap-2.5">
                      {item.icon}
                      <span>{item.label}</span>
                    </span>
                    {item.id === 'warnings' && activeWarningsCount > 0 && (
                      <span
                        className={`rounded-full px-1.5 py-0.5 text-[11px] font-bold ${
                          selected ? 'bg-white/20 text-white' : 'bg-rose-500 text-white'
                        }`}
                      >
                        {activeWarningsCount}
                      </span>
                    )}
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      {/* Desktop Sidebar */}
      <aside className="hidden w-68 shrink-0 flex-col bg-civic-navy text-white lg:flex">
        <div className="border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-amber-500/20 text-amber-400">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-white">GrievanceIQ MP</h1>
              <p className="text-[11px] text-slate-300">Prevent Repeat Grievances</p>
            </div>
          </div>
          <p className="mt-2.5 rounded bg-slate-800/80 px-2.5 py-1.5 text-[11px] italic text-amber-200">
            "Don&apos;t Just Resolve Complaints. Prevent Their Return."
          </p>
        </div>
        {renderNav()}
        <div className="border-t border-slate-800 px-4 py-3 text-[11px] text-slate-400">
          <p className="font-semibold text-slate-300">Future CM Helpline 181 Ready</p>
          <p>Human-in-the-loop decision support · PII redacted</p>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation Menu">
          <div className="fixed inset-0 bg-slate-900/60" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 flex w-72 flex-col bg-civic-navy text-white">
            <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
              <span className="font-bold">GrievanceIQ MP</span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation menu"
                className="rounded p-1 text-slate-300 hover:bg-slate-800"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderNav()}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                aria-label="Open navigation menu"
                className="rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-100 lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div>
                <h2 className="text-lg font-bold text-slate-900">{activeItem?.label ?? 'GrievanceIQ MP'}</h2>
                <p className="text-xs text-slate-500">
                  Madhya Pradesh Public Service Root-Cause &amp; Repeat-Prevention Intelligence
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className="rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800">
                Dataset: {activeDatasetName ?? 'Loading...'}
              </span>
            </div>
          </div>
          <div className="mt-2.5">
            <DataDisclaimer compact datasetName={activeDatasetName} />
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
}
