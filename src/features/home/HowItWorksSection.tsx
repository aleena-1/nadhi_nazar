import React from 'react';
import { BellRing, Eye, GitMerge } from 'lucide-react';
import { DETECTION_PIPELINE } from '../../data/mockSignals';
import { SectionHeader } from '../../components/ui/SectionHeader';

const STEP_ICONS = [Eye, GitMerge, BellRing];

export const HowItWorksSection: React.FC = () => {
  return (
    <section
      id="how-it-works"
      className="scroll-mt-20 border-b border-civic-border bg-river-50 py-16 sm:py-24"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <SectionHeader
          eyebrow="How NadhiNazar Works"
          title="From a single tap observation to neighbourhood protection"
          description="One household report can be a local plumbing issue. Multiple correlated reports along the same feeder line become an unmistakable early-warning signal."
          align="center"
        />

        <div className="mt-12 grid gap-6 md:grid-cols-3">
          {DETECTION_PIPELINE.map((layer, idx) => {
            const Icon = STEP_ICONS[idx] ?? Eye;
            return (
              <article
                key={layer.step}
                className="relative flex flex-col justify-between rounded-2xl border border-civic-border bg-white p-6 shadow-xs transition hover:-translate-y-0.5 hover:border-river-700/35 hover:shadow-md"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-river-900 text-teal-300 shadow-xs">
                      <Icon className="h-5 w-5" />
                    </div>
                    <span className="font-mono text-sm font-bold text-river-700/70">
                      STEP {layer.step}
                    </span>
                  </div>

                  <h3 className="mt-5 text-xl font-bold tracking-tight text-river-950">
                    {layer.title}
                  </h3>
                  <p className="mt-2.5 text-sm leading-relaxed text-civic-muted">
                    {layer.description}
                  </p>
                </div>

                <div className="mt-6 rounded-xl border border-river-700/15 bg-river-50 px-3.5 py-2.5 font-mono text-xs font-medium text-river-900">
                  {layer.signalExample}
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
};
