import { IconChartPie, IconHome, IconListDetails, IconSettings, type Icon } from '@tabler/icons-react';

export interface NavItem {
  icon: Icon;
  label: string;
  path: string;
  /** Other routes that keep this tab highlighted. */
  match?: string[];
}

export const LEFT_TABS: NavItem[] = [
  { icon: IconHome, label: 'Главная', path: '/', match: ['/budgets'] },
  { icon: IconListDetails, label: 'История', path: '/transactions' },
];
export const RIGHT_TABS: NavItem[] = [
  { icon: IconChartPie, label: 'Анализ', path: '/analytics' },
  { icon: IconSettings, label: 'Настройки', path: '/settings', match: ['/deferred'] },
];
export const ALL_TABS = [...LEFT_TABS, ...RIGHT_TABS];

export function isActive(item: NavItem, pathname: string) {
  return pathname === item.path || (item.match ?? []).some(p => pathname.startsWith(p));
}
