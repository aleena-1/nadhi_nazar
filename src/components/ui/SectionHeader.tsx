import React from 'react';

interface SectionHeaderProps {
  eyebrow: string;
  title: string;
  description: string;
  align?: 'left' | 'center';
}

export const SectionHeader: React.FC<SectionHeaderProps> = ({
  eyebrow,
  title,
  description,
  align = 'left',
}) => {
  const alignClasses =
    align === 'center' ? 'mx-auto text-center items-center' : 'text-left items-start';

  return (
    <div className={`flex max-w-2xl flex-col gap-3 ${alignClasses}`}>
      <span className="inline-flex items-center gap-2 rounded-full border border-river-700/20 bg-river-100/80 px-3 py-1 font-mono text-xs font-semibold uppercase tracking-wider text-river-800">
        {eyebrow}
      </span>
      <h2 className="text-3xl font-extrabold tracking-tight text-river-950 sm:text-4xl">
        {title}
      </h2>
      <p className="text-base leading-relaxed text-civic-muted sm:text-lg">
        {description}
      </p>
    </div>
  );
};
