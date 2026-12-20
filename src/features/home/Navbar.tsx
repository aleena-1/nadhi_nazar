import React, { useEffect, useState } from 'react';
import { Menu, Radio, X } from 'lucide-react';
import { NadhiNazarLogo } from '../../components/brand/NadhiNazarLogo';

interface NavbarProps {
  onOpenTestSignal: () => void;
}

const NAV_LINKS = [
  { label: 'Signal Radar', href: '#radar' },
  { label: 'My Reports', href: '#my-reports' },
  { label: 'Insights', href: '#insights' },
  { label: 'Authority Connect', href: '#authority' },
  { label: 'How It Works', href: '#how-it-works' },
  { label: 'Civic Principles', href: '#principles' },
];

export const Navbar: React.FC<NavbarProps> = ({ onOpenTestSignal }) => {
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (!mobileOpen) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMobileOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [mobileOpen]);

  return (
    <header className="sticky top-0 z-40 border-b border-civic-border/80 bg-river-50/85 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
        <a
          href="#top"
          className="rounded-lg focus:outline-none focus-visible:ring-2 focus-visible:ring-river-700"
          aria-label="NadhiNazar home"
        >
          <NadhiNazarLogo size="md" showTagline={false} />
        </a>

        <nav className="hidden items-center gap-4 lg:gap-6 md:flex" aria-label="Primary">
          {NAV_LINKS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="text-sm font-semibold text-civic-muted transition-colors hover:text-river-900"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          <a
            href="#radar"
            className="inline-flex items-center gap-2 rounded-lg border border-civic-border bg-white px-3.5 py-2 text-sm font-semibold text-river-900 shadow-xs transition hover:border-river-700/40 hover:bg-river-100/50"
          >
            <Radio className="h-4 w-4 text-river-700" />
            Live Radar
          </a>
          <button
            type="button"
            onClick={onOpenTestSignal}
            className="inline-flex cursor-pointer items-center justify-center rounded-lg bg-river-900 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-river-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-river-700 focus-visible:ring-offset-2"
          >
            Log Test Signal
          </button>
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          className="inline-flex cursor-pointer items-center justify-center rounded-lg border border-civic-border bg-white p-2 text-river-900 md:hidden"
          aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
          aria-expanded={mobileOpen}
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div className="border-t border-civic-border bg-white px-4 py-4 md:hidden">
          <div className="flex flex-col gap-3">
            {NAV_LINKS.map((item) => (
              <a
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="rounded-md px-2 py-1.5 text-sm font-semibold text-civic-ink hover:bg-river-100/70"
              >
                {item.label}
              </a>
            ))}
            <button
              type="button"
              onClick={() => {
                setMobileOpen(false);
                onOpenTestSignal();
              }}
              className="mt-2 inline-flex cursor-pointer items-center justify-center rounded-lg bg-river-900 px-4 py-2.5 text-sm font-semibold text-white"
            >
              Log Test Signal
            </button>
          </div>
        </div>
      )}
    </header>
  );
};
