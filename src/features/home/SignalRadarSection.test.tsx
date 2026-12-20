import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { SignalRadarSection } from './SignalRadarSection';

const baseProps = {
  signals: [],
  selectedId: '',
  filter: 'all' as const,
  onFilterChange: vi.fn(),
  onSelectId: vi.fn(),
  onOpenTestSignal: vi.fn(),
  liveMode: true,
  isLoading: false,
  loadError: '',
  onRetry: vi.fn(),
};

describe('SignalRadarSection', () => {
  it('shows the empty live-state message', () => {
    render(<SignalRadarSection {...baseProps} />);

    expect(screen.getByText(/No incidents have been reported yet/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Submit Household Report/i })).toBeInTheDocument();
  });

  it('shows API errors and retries when requested', () => {
    const onRetry = vi.fn();
    render(<SignalRadarSection {...baseProps} loadError="Unable to reach the API." onRetry={onRetry} />);

    expect(screen.getByRole('alert')).toHaveTextContent('Unable to reach the API.');
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
    expect(onRetry).toHaveBeenCalledOnce();
  });
});
