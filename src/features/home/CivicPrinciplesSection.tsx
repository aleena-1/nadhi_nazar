import React from 'react';
import { Code2, LockKeyhole, RadioTower, ShieldAlert } from 'lucide-react';
import { SectionHeader } from '../../components/ui/SectionHeader';

const PRINCIPLES = [
  {
    icon: LockKeyhole,
    title: 'Block-level privacy by design',
    description:
      'Reports anchor to street segments and feeder zones rather than apartment numbers or personal identities—protecting residents while preserving hydrological accuracy.',
  },
  {
    icon: ShieldAlert,
    title: 'Corroboration over rumour',
    description:
      'A single unverified report never triggers a ward-wide alert. Spatial and temporal clustering separates isolated plumbing faults from shared supply incidents.',
  },
  {
    icon: RadioTower,
    title: 'Built for everyday connectivity',
    description:
      'Designed as a lightweight web client that works reliably on modest mobile connections during morning supply windows or severe weather disruptions.',
  },
  {
    icon: Code2,
    title: 'Open civic infrastructure',
    description:
      'Built exclusively on free, open-source tooling with clean data contracts ready for Resident Welfare Associations, ward volunteers, and municipal dashboards.',
  },
];

export const CivicPrinciplesSection: React.FC = () => {
  return (
    <section
      id="principles"
      className="scroll-mt-20 border-b border-civic-border bg-white py-16 sm:py-24"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid gap-12 lg:grid-cols-12 lg:items-start">
          <div className="lg:col-span-5">
            <SectionHeader
              eyebrow="Civic-Tech Architecture"
              title="Trusted early warnings require civic restraint"
              description="Water alerts affect public calm and daily routines. Every layer of NadhiNazar is engineered for high signal clarity, resident privacy, and open community governance."
            />

            <div className="mt-8 rounded-2xl border border-river-700/20 bg-river-50 p-5">
              <p className="font-mono text-xs font-semibold uppercase tracking-wider text-river-800">
                Platform Roadmap Status
              </p>
              <p className="mt-2 text-sm leading-relaxed text-civic-ink">
                <strong>Current:</strong> Preview mode provides simulated browser
                data; live mode connects the React client to the FastAPI API and
                its deterministic incident detection pipeline. AWS adapters and
                SAM infrastructure are prepared for an operator-reviewed deployment.
              </p>
            </div>
          </div>

          <div className="grid gap-5 sm:grid-cols-2 lg:col-span-7">
            {PRINCIPLES.map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.title}
                  className="rounded-2xl border border-civic-border bg-river-50/55 p-6 transition hover:border-river-700/35 hover:bg-white hover:shadow-sm"
                >
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-river-100 text-river-800">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-base font-bold text-river-950">
                    {item.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-civic-muted">
                    {item.description}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
};
