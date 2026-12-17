import { lazy, Suspense } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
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
import { AllServicesPage } from './pages/AllServicesPage';
import { BudgetsPage } from './features/finance/BudgetsPage';
import { Layout } from './features/shell/Layout';
import { FoodLayout } from './features/food/components/FoodLayout';
import { TodayPage } from './features/food/TodayPage';
import { MenuPage } from './features/food/MenuPage';
import { ShoppingPage } from './features/food/ShoppingPage';
import { PantryPage } from './features/food/PantryPage';
import { RecipesPage } from './features/food/RecipesPage';
import { RecipePage } from './features/food/RecipePage';
import { RecipeEditorPage } from './features/food/RecipeEditorPage';
import { TransferNewPage } from './features/food/TransferNewPage';
import { TransfersPage } from './features/food/TransfersPage';
import { JournalLayout } from './features/journal/components/JournalLayout';
import { JournalTodayPage } from './features/journal/TodayPage';
import { JournalHistoryPage } from './features/journal/HistoryPage';
import { JournalEntryPage } from './features/journal/EntryPage';
import { JournalAnalyticsPage } from './features/journal/AnalyticsPage';
import { JournalSettingsPage } from './features/journal/SettingsPage';
import { Center, Loader } from '@mantine/core';

const WardrobePage = lazy(() => import('./features/wardrobe/WardrobePage').then(m => ({ default: m.WardrobePage })));
const OutfitsPage = lazy(() => import('./features/wardrobe/OutfitsPage').then(m => ({ default: m.OutfitsPage })));
const OutfitEditorPage = lazy(() =>
  import('./features/wardrobe/OutfitEditorPage').then(m => ({ default: m.OutfitEditorPage })));

/** A lazily loaded screen; the app shell and tab bar stay put while its code loads. */
function Lazy({ children }: { children: React.ReactNode }) {
  return (
    <Suspense fallback={<Center h="60dvh"><Loader type="dots" /></Center>}>
      {children}
    </Suspense>
  );
}

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return null;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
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
        <Route path="services" element={<AllServicesPage />} />
        <Route path="budgets" element={<BudgetsPage />} />
        <Route path="food" element={<FoodLayout />}>
          <Route index element={<TodayPage />} />
          <Route path="menu" element={<MenuPage />} />
          <Route path="shopping" element={<ShoppingPage />} />
          <Route path="pantry" element={<PantryPage />} />
          <Route path="recipes" element={<RecipesPage />} />
          <Route path="recipes/new" element={<RecipeEditorPage />} />
          <Route path="recipes/:id" element={<RecipePage />} />
          <Route path="recipes/:id/edit" element={<RecipeEditorPage />} />
          <Route path="transfers" element={<TransfersPage />} />
          <Route path="transfers/new" element={<TransferNewPage />} />
          {/* Old Food v1 routes */}
          <Route path="catalog" element={<Navigate to="/food/recipes" replace />} />
          <Route path="guide" element={<Navigate to="/food/recipes" replace />} />
        </Route>
        {FEATURES.journal ? (
          <Route path="journal" element={<JournalLayout />}>
            <Route index element={<JournalTodayPage />} />
            <Route path="history" element={<JournalHistoryPage />} />
            <Route path="analytics" element={<JournalAnalyticsPage />} />
            <Route path="settings" element={<JournalSettingsPage />} />
            <Route path="entries/:id" element={<JournalEntryPage />} />
          </Route>
        ) : (
          <Route path="journal/*" element={<Navigate to="/" replace />} />
        )}
        <Route path="wardrobe" element={<Lazy><WardrobePage /></Lazy>} />
        <Route path="wardrobe/outfits" element={<Lazy><OutfitsPage /></Lazy>} />
        <Route path="wardrobe/outfits/new" element={<Lazy><OutfitEditorPage /></Lazy>} />
        <Route path="wardrobe/outfits/:id" element={<Lazy><OutfitEditorPage /></Lazy>} />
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
