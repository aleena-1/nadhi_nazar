import React from 'react';
import { NadhiNazarLogo } from '../../components/brand/NadhiNazarLogo';

interface FooterProps {
  liveMode: boolean;
}

export const Footer: React.FC<FooterProps> = ({ liveMode }) => {
  return (
    <footer className="bg-river-950 text-river-100">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-8 border-b border-white/10 pb-8 md:flex-row md:items-center">
          <NadhiNazarLogo size="md" showTagline tone="light" />

          <div className="flex flex-wrap items-center gap-6 text-sm text-river-200/80">
            <a href="#radar" className="transition hover:text-white">
              Signal Radar
            </a>
            <a href="#how-it-works" className="transition hover:text-white">
              How It Works
            </a>
            <a href="#principles" className="transition hover:text-white">
              Civic Principles
            </a>
          </div>
        </div>

        <div className="mt-6 flex flex-col justify-between gap-4 text-xs text-river-200/70 sm:flex-row sm:items-center">
          <p>
            NadhiNazar · Community-powered water supply incident detection and
            early-warning platform.
          </p>
          <p className="font-mono">
            {liveMode
              ? 'Live API · Data returned by the configured NadhiNazar backend'
              : 'Frontend Preview · Simulated sample data (browser-only)'}
          </p>
        </div>
      </div>
    </footer>
  );
};
