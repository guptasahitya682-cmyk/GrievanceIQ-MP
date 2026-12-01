import { useCallback, useEffect, useState } from 'react';
import { api } from './api/client';
import { Layout } from './components/Layout';
import { DatasetManagement } from './pages/DatasetManagement';
import { EarlyWarningCentre } from './pages/EarlyWarningCentre';
import { ExecutiveDashboard } from './pages/ExecutiveDashboard';
import { GeographicIntelligence } from './pages/GeographicIntelligence';
import { InterventionTracker } from './pages/InterventionTracker';
import { MethodologyAuditLog } from './pages/MethodologyAuditLog';
import { PreventionRecommendations } from './pages/PreventionRecommendations';
import { RepeatPatternRadar } from './pages/RepeatPatternRadar';
import { ReportsAnalytics } from './pages/ReportsAnalytics';
import { RootCauseExplorer } from './pages/RootCauseExplorer';
import type { PageId } from './types';

export function App() {
  const [activePage, setActivePage] = useState<PageId>('dashboard');
  const [refreshSignal, setRefreshSignal] = useState(0);
  const [activeDatasetName, setActiveDatasetName] = useState('Loading...');
  const [activeWarningsCount, setActiveWarningsCount] = useState(0);

  const syncHeaderMeta = useCallback(() => {
    api
      .getDashboard()
      .then((res) => {
        setActiveDatasetName(res.dataset.name);
        setActiveWarningsCount(res.kpis.active_warnings);
      })
      .catch((err: Error) => {
        setActiveDatasetName(`API Error: ${err.message}`);
      });
  }, []);

  const handleDashboardMeta = useCallback((meta: { datasetName: string; activeWarnings: number }) => {
    setActiveDatasetName(meta.datasetName);
    setActiveWarningsCount(meta.activeWarnings);
  }, []);

  useEffect(() => {
    if (activePage !== 'dashboard') {
      syncHeaderMeta();
    }
  }, [activePage, syncHeaderMeta, refreshSignal]);

  const bumpRefresh = () => setRefreshSignal((s) => s + 1);

  const renderPage = () => {
    switch (activePage) {
      case 'dashboard':
        return (
          <ExecutiveDashboard
            onNavigate={setActivePage}
            refreshSignal={refreshSignal}
            onMetaLoaded={handleDashboardMeta}
          />
        );
      case 'radar':
        return <RepeatPatternRadar refreshSignal={refreshSignal} />;
      case 'root-causes':
        return <RootCauseExplorer refreshSignal={refreshSignal} />;
      case 'geography':
        return <GeographicIntelligence refreshSignal={refreshSignal} />;
      case 'recommendations':
        return <PreventionRecommendations refreshSignal={refreshSignal} />;
      case 'interventions':
        return <InterventionTracker refreshSignal={refreshSignal} />;
      case 'warnings':
        return <EarlyWarningCentre refreshSignal={refreshSignal} onAlertsUpdated={syncHeaderMeta} />;
      case 'datasets':
        return <DatasetManagement onDatasetChanged={bumpRefresh} />;
      case 'reports':
        return <ReportsAnalytics refreshSignal={refreshSignal} />;
      case 'methodology':
        return <MethodologyAuditLog refreshSignal={refreshSignal} />;
      default:
        return <ExecutiveDashboard onNavigate={setActivePage} refreshSignal={refreshSignal} />;
    }
  };

  return (
    <Layout
      activePage={activePage}
      onNavigate={setActivePage}
      activeDatasetName={activeDatasetName}
      activeWarningsCount={activeWarningsCount}
    >
      {renderPage()}
    </Layout>
  );
}

export default App;
