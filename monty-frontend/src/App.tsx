import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { useAuth } from './hooks/useAuth';
import { LoginPage } from './pages/LoginPage';
import { HomePage } from './features/home/HomePage';
import { AddTransactionPage } from './features/add/AddTransactionPage';
import { SettingsPage } from './features/settings/SettingsPage';
import { NotificationsSettingsPage } from './pages/NotificationsSettingsPage';
import { FEATURES } from './lib/features';
import { AnalyticsPage } from './features/analytics/AnalyticsPage';
import { HistoryPage } from './features/history/HistoryPage';
import { DeferredPage } from './features/deferred/DeferredPage';
import { BudgetsPage } from './features/finance/BudgetsPage';
import { Layout } from './features/shell/Layout';
import { HowItWorksPage } from './features/help/HowItWorksPage';

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return null;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }

  return <>{children}</>;
}

function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<HomePage />} />
        <Route path="transactions" element={<HistoryPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="settings/notifications"
          element={FEATURES.notifications ? <NotificationsSettingsPage /> : <Navigate to="/settings" replace />} />
        <Route path="deferred" element={<DeferredPage />} />
        <Route path="analytics" element={<AnalyticsPage />} />
        <Route path="budgets" element={<BudgetsPage />} />
        <Route path="how" element={<HowItWorksPage />} />
        {/* Removed services: old links and Telegram buttons land on the home screen. */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
      <Route
        path="/add"
        element={
          <ProtectedRoute>
            <AddTransactionPage />
          </ProtectedRoute>
        }
      />
    </Routes>
  );
}

export default App;
