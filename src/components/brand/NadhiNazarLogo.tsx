import React from 'react';

interface NadhiNazarLogoProps {
  showTagline?: boolean;
  size?: 'sm' | 'md' | 'lg';
  tone?: 'dark' | 'light';
}

export const NadhiNazarLogo: React.FC<NadhiNazarLogoProps> = ({
  showTagline = false,
  size = 'md',
  tone = 'dark',
}) => {
  const iconDimensions =
    size === 'sm' ? 'h-8 w-8' : size === 'lg' ? 'h-12 w-12' : 'h-10 w-10';
  const titleSize =
    size === 'sm' ? 'text-lg' : size === 'lg' ? 'text-2xl' : 'text-xl';

  const wordmarkPrimary = tone === 'light' ? 'text-white' : 'text-river-900';
  const wordmarkAccent = tone === 'light' ? 'text-teal-300' : 'text-river-700';
  const taglineColor =
    tone === 'light' ? 'text-river-100/80' : 'text-civic-muted';

  return (
    <div className="inline-flex items-center gap-3 select-none">
      {/* Custom water-eye & hydro-ripple civic mark */}
      <svg
        viewBox="0 0 48 48"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className={`${iconDimensions} shrink-0`}
        aria-hidden="true"
      >
        <rect
          x="2"
          y="2"
          width="44"
          height="44"
          rx="12"
          fill={tone === 'light' ? '#0E4F61' : '#0B3B49'}
        />
        {/* Outer hydro-eye contour */}
        <path
          d="M8 24C12.2 16.5 17.8 13 24 13C30.2 13 35.8 16.5 40 24C35.8 31.5 30.2 35 24 35C17.8 35 12.2 31.5 8 24Z"
          stroke="#5EEAD4"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {/* Concentric signal ring */}
        <circle
          cx="24"
          cy="24"
          r="6.25"
          stroke="#BAE6FD"
          strokeWidth="1.6"
          strokeDasharray="2.5 2"
        />
        {/* Water droplet pupil */}
        <path
          d="M24 19.2C24 19.2 27.6 22.9 27.6 25.3C27.6 27.3 26 28.9 24 28.9C22 28.9 20.4 27.3 20.4 25.3C20.4 22.9 24 19.2 24 19.2Z"
          fill="#2DD4BF"
        />
      </svg>

      <div className="flex flex-col leading-none">
        <span
          className={`${titleSize} font-extrabold tracking-tight ${wordmarkPrimary}`}
        >
          Nadhi<span className={wordmarkAccent}>Nazar</span>
        </span>
        {showTagline && (
          <span className={`mt-1 text-xs font-medium tracking-wide ${taglineColor}`}>
            See the signals. Protect the neighbourhood.
          </span>
        )}
      </div>
    </div>
  );
};
