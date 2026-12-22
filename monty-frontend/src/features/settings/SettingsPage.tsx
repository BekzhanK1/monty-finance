import { Container, Skeleton, Stack } from '@mantine/core';
import { IconBell, IconDownload, IconFileImport, IconHelpCircle, IconSparkles } from '@tabler/icons-react';
import { useCallback, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { haptic } from '../../lib/telegram';
import { EmptyState, ListRow, PageHeader, Section } from '../../ui';
import { useSecretTap } from '../deferred/secretTap';
import { useCategories, useSettings } from '../finance/queries';
import { CategorySections } from './components/CategorySections';
import { CategorySheet } from './components/CategorySheet';
import { BudgetSection, GoalSection } from './components/MoneySections';
import { SettingSheet } from './components/SettingSheet';
import { FEATURES } from '../../lib/features';
import { ClaudeSheet } from '../claude/ClaudeSheet';
import { ExportSheet } from '../export/ExportSheet';
import { StatementSheet } from '../statement/StatementSheet';
import { useBudgetConfigs } from './queries';
import { plannedSavings, plannedSpending, withLimits } from './settings';
import { HelpButton } from '../help/HelpButton';
import type { CategoryDraft, SettingKey } from './types';

export function SettingsPage() {
  const navigate = useNavigate();
  // Five quick taps on the title open the hidden «Отложенные» screen.
  const openDeferred = useSecretTap(useCallback(() => {
    haptic('heavy');
    navigate('/deferred');
  }, [navigate]));
  const settings = useSettings();
  const budgets = useBudgetConfigs();
  const categories = useCategories();
  const [field, setField] = useState<SettingKey | null>(null);
  const [category, setCategory] = useState<CategoryDraft | null>(null);
  const [exporting, setExporting] = useState(false);
  // `?statement=<file id>`: opened from the bot's message about a shared PDF.
  const [params, setParams] = useSearchParams();
  const sharedFile = params.get('statement') ?? undefined;
  const [importing, setImporting] = useState(sharedFile !== undefined);
  const [claude, setClaude] = useState(false);
  const isError = settings.isError || budgets.isError || categories.isError;
  const rows = categories.data && budgets.data ? withLimits(categories.data, budgets.data) : null;

  return (
    <Container size="sm" pb="var(--monty-page-pb)">
      <PageHeader title={<span onClick={openDeferred}>Настройки</span>} right={<HelpButton topic="budget" />} />
      <Stack gap="lg" mt="sm">
        <Section>
          <ListRow leading={<IconFileImport size={22} style={{ color: 'var(--monty-accent)' }} />} title="Загрузить выписку"
            subtitle="Kaspi или Freedom, PDF" chevron onClick={() => { haptic('light'); setImporting(true); }} />
        </Section>
        {FEATURES.notifications && (
          <Section>
            <ListRow leading={<IconBell size={22} style={{ color: 'var(--monty-accent)' }} />} title="Уведомления"
              subtitle="Утренняя сводка и итоги дня" chevron
              onClick={() => navigate('/settings/notifications')} />
          </Section>
        )}
        {isError ? (
          <EmptyState icon="⚠️" title="Не удалось загрузить настройки"
            action={{ label: 'Повторить', onClick: () => { void settings.refetch(); void budgets.refetch(); void categories.refetch(); } }} />
        ) : !settings.data || !rows ? (
          <Stack gap="lg"><Skeleton h={170} radius="lg" /><Skeleton h={120} radius="lg" /><Skeleton h={220} radius="lg" /></Stack>
        ) : (
          <>
            <BudgetSection settings={settings.data} plannedSpending={plannedSpending(rows)} plannedSavings={plannedSavings(rows)}
              onEdit={key => { haptic('light'); setField(key); }} />
            {/* Limits change often, the goal rarely: categories come first. */}
            <CategorySections budgets={rows}
              onEdit={draft => { haptic('light'); setCategory(draft); }} />
            <GoalSection settings={settings.data} onEdit={key => { haptic('light'); setField(key); }} />
          </>
        )}
        <Section>
          <ListRow leading={<IconHelpCircle size={22} style={{ color: 'var(--monty-accent)' }} />} title="Как считает Монти"
            subtitle="Период, план, остаток на день, аналитика" chevron onClick={() => navigate('/how')} />
          <ListRow divider leading={<IconDownload size={22} style={{ color: 'var(--monty-accent)' }} />} title="Экспорт операций"
            subtitle="За период или за всё время — в таблицу" chevron onClick={() => setExporting(true)} />
          <ListRow divider leading={<IconSparkles size={22} style={{ color: 'var(--monty-accent)' }} />} title="Claude"
            subtitle="Спрашивайте Claude про ваши траты" chevron onClick={() => setClaude(true)} />
        </Section>
      </Stack>
      {field && settings.data && (
        <SettingSheet key={field} field={field} initial={settings.data[field] ?? ''} onClose={() => setField(null)} />
      )}
      {exporting && <ExportSheet onClose={() => setExporting(false)} />}
      {importing && <StatementSheet telegramFileId={sharedFile}
        onClose={() => { setImporting(false); setParams({}, { replace: true }); }} />}
      {claude && <ClaudeSheet onClose={() => setClaude(false)} />}
      {category && (
        <CategorySheet key={category.id ?? 'new'} initial={category} onClose={() => setCategory(null)} />
      )}
    </Container>
  );
}
