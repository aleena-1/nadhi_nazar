import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { MOCK_SIGNALS } from './data/mockSignals';
import { API_BASE_URL, ApiClientError, fetchIncidents, fetchLocalities, isLiveApiConfigured, seedDemoScenario, submitReport } from './services/apiClient';
import { CivicPrinciplesSection } from './features/home/CivicPrinciplesSection';
import { AuthorityConnectSection } from './features/home/AuthorityConnectSection';
import { Footer } from './features/home/Footer';
import { HistoryInsightsSection } from './features/home/HistoryInsightsSection';
import { HeroSection } from './features/home/HeroSection';
import { HowItWorksSection } from './features/home/HowItWorksSection';
import { MyReportsSection } from './features/home/MyReportsSection';
import { Navbar } from './features/home/Navbar';
import {
  SignalRadarSection,
  type SignalFilterValue,
} from './features/home/SignalRadarSection';
import { TestSignalModal } from './features/home/TestSignalModal';
import type { CreateReportPayload, LocalityOption, ResidentReportRecord, WaterSignal } from './types/signal';

export const App: React.FC = () => {
  const liveMode = isLiveApiConfigured();
  const canSeedDemo = (() => {
    if (!liveMode || !import.meta.env.DEV) return false;
    try {
      const host = new URL(API_BASE_URL).hostname;
      return host === 'localhost' || host === '127.0.0.1' || host === '::1';
    } catch {
      return false;
    }
  })();
  const [signals, setSignals] = useState<WaterSignal[]>(liveMode ? [] : MOCK_SIGNALS);
  const [localities, setLocalities] = useState<LocalityOption[]>([]);
  const [isLoading, setIsLoading] = useState(liveMode);
  const [loadError, setLoadError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [selectedSignalId, setSelectedSignalId] = useState<string>(
    MOCK_SIGNALS[0].id
  );
  const [filter, setFilter] = useState<SignalFilterValue>('all');
  const [nextSignalNumber, setNextSignalNumber] = useState<number>(2050);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [myReports, setMyReports] = useState<ResidentReportRecord[]>(() => {
    if (typeof window === 'undefined') return [];
    try {
      const stored = window.localStorage.getItem('nadhinazar-my-reports');
      return stored ? (JSON.parse(stored) as ResidentReportRecord[]) : [];
    } catch {
      return [];
    }
  });

  const activeAlertCount = useMemo(
    () => signals.filter((s) => s.severity !== 'resolved').length,
    [signals]
  );

  const featuredSignal = signals[0] ?? (liveMode ? undefined : MOCK_SIGNALS[0]);

  const loadLiveData = useCallback(async () => {
    if (!liveMode) return;
    setIsLoading(true);
    setLoadError('');
    try {
      const [nextLocalities, nextSignals] = await Promise.all([fetchLocalities(), fetchIncidents()]);
      setLocalities(nextLocalities);
      setSignals(nextSignals);
      setSelectedSignalId((current) => nextSignals.some((signal) => signal.id === current) ? current : (nextSignals[0]?.id ?? ''));
    } catch (error) {
      setLoadError(error instanceof ApiClientError ? error.message : 'Could not load live incidents.');
    } finally {
      setIsLoading(false);
    }
  }, [liveMode]);

  useEffect(() => { void loadLiveData(); }, [loadLiveData]);

  useEffect(() => {
    try {
      window.localStorage.setItem('nadhinazar-my-reports', JSON.stringify(myReports));
    } catch {
      // Local report history is an enhancement; submission must not fail if storage is unavailable.
    }
  }, [myReports]);

  const handleAddPreviewSignal = (newSignal: WaterSignal) => {
    setSignals((prev) => [newSignal, ...prev]);
    setMyReports((prev) => [{
      reportId: `REP-${newSignal.id}`,
      submittedAt: new Date().toISOString(),
      localityLabel: newSignal.neighbourhood,
      categoryLabel: newSignal.categoryLabel,
      summary: newSignal.summary,
      incidentId: newSignal.id,
      incidentSeverity: newSignal.severity,
      verificationStatus: newSignal.verificationStatus,
      duplicateSuppressed: false,
      isSimulated: true,
    }, ...prev].slice(0, 25));
    setFilter('all');
    setSelectedSignalId(newSignal.id);
    setNextSignalNumber((prev) => prev + 1);
    const radarEl = document.getElementById('radar');
    radarEl?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const handleSubmitReport = async (payload: CreateReportPayload) => {
    setIsSubmitting(true);
    setSubmitError('');
    try {
      const result = await submitReport(payload);
      const submittedLocality = localities.find((locality) => locality.localityId === payload.localityId);
      setMyReports((prev) => [{
        reportId: result.reportId,
        submittedAt: new Date().toISOString(),
        localityLabel: submittedLocality ? `${submittedLocality.wardName} · ${submittedLocality.neighbourhood}` : payload.localityId,
        categoryLabel: result.incident?.categoryLabel ?? payload.category,
        summary: payload.summary,
        incidentId: result.incident?.id ?? null,
        incidentSeverity: result.incident?.severity ?? null,
        verificationStatus: result.incident?.verificationStatus ?? null,
        duplicateSuppressed: result.duplicateSuppressed,
      }, ...prev].slice(0, 25));
      setFilter('all');
      setSelectedSignalId(result.incident?.id ?? '');
      setIsModalOpen(false);
      document.getElementById('radar')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      try {
        const refreshed = await fetchIncidents();
        setSignals(refreshed);
        setSelectedSignalId(result.incident?.id ?? refreshed[0]?.id ?? '');
      } catch (error) {
        setLoadError(error instanceof ApiClientError ? error.message : 'Report submitted, but incidents could not refresh.');
      }
    } catch (error) {
      setSubmitError(error instanceof ApiClientError ? error.message : 'Could not submit this report.');
      throw error;
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSeedDemo = async () => {
    setLoadError('');
    try {
      await seedDemoScenario();
      await loadLiveData();
    } catch (error) {
      setLoadError(error instanceof ApiClientError ? error.message : 'Could not seed the demo scenario.');
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-river-50 text-civic-ink">
      <Navbar onOpenTestSignal={() => setIsModalOpen(true)} />

      <main className="flex-1">
        <HeroSection
          featuredSignal={featuredSignal}
          activeAlertCount={activeAlertCount}
          liveMode={liveMode}
          onOpenTestSignal={() => setIsModalOpen(true)}
        />

        <SignalRadarSection
          signals={signals}
          selectedId={selectedSignalId}
          filter={filter}
          onFilterChange={setFilter}
          onSelectId={setSelectedSignalId}
          onOpenTestSignal={() => setIsModalOpen(true)}
          onSeedDemo={canSeedDemo ? () => void handleSeedDemo() : undefined}
          liveMode={liveMode}
          isLoading={isLoading}
          loadError={loadError}
          onRetry={() => void loadLiveData()}
        />

        <MyReportsSection reports={myReports} liveMode={liveMode} />
        <HistoryInsightsSection signals={signals} liveMode={liveMode} />
        <AuthorityConnectSection featuredSignal={featuredSignal} />

        <HowItWorksSection />

        <CivicPrinciplesSection />
      </main>

      <Footer liveMode={liveMode} />

      <TestSignalModal
        isOpen={isModalOpen}
        nextSignalNumber={nextSignalNumber}
        onClose={() => setIsModalOpen(false)}
        onSubmitSignal={handleAddPreviewSignal}
        liveMode={liveMode}
        localities={localities}
        isSubmitting={isSubmitting}
        submitError={submitError}
        onSubmitReport={handleSubmitReport}
      />
    </div>
  );
};

export default App;
