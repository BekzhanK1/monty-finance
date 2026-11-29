import { SegmentedControl } from '@mantine/core';
import { useLocation, useNavigate } from 'react-router-dom';
import { haptic } from '../../../lib/telegram';

const TABS = [
  { value: '/wardrobe', label: 'Вещи' },
  { value: '/wardrobe/outfits', label: 'Луки' },
];

export function WardrobeTabs() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  return (
    <SegmentedControl
      fullWidth
      mt="sm"
      radius="xl"
      data={TABS}
      value={pathname.startsWith('/wardrobe/outfits') ? '/wardrobe/outfits' : '/wardrobe'}
      onChange={path => {
        haptic('selection');
        navigate(path);
      }}
    />
  );
}
