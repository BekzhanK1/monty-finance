import { Badge, Box, Text, UnstyledButton } from '@mantine/core';
import { useNavigate } from 'react-router-dom';
import type { Icon } from '@tabler/icons-react';
import { SketchFrame, seedOf } from '../../ui';
import { haptic } from '../../lib/telegram';
import type { ServiceDef } from './catalog';

interface ServiceTileProps {
  title: string;
  icon: Icon;
  tint: string;
  soon?: boolean;
  onClick: () => void;
}

/** Service shortcut: an icon in a pencil-ringed tinted circle + short label. */
export function ServiceTile({ title, icon: Icon, tint, soon, onClick }: ServiceTileProps) {
  return (
    <UnstyledButton
      onClick={() => {
        haptic('light');
        onClick();
      }}
      className="monty-pressable"
      style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, minWidth: 0 }}
    >
      <Box
        style={{
          position: 'relative',
          width: 52,
          height: 52,
          display: 'grid',
          placeItems: 'center',
          color: tint,
          opacity: soon ? 0.75 : 1,
        }}
      >
        <Box
          aria-hidden
          style={{
            position: 'absolute',
            inset: 1,
            transform: 'translate(1.5px, 1.5px)',
            borderRadius: '50%',
            background: `color-mix(in srgb, ${tint} 16%, transparent)`,
          }}
        />
        <SketchFrame shape="ellipse" size={{ width: 52, height: 52 }} seed={seedOf(title)} passes={1} strokeWidth={1.1} opacity={0.55} />
        <Icon size={26} stroke={1.8} style={{ position: 'relative' }} />
        {soon && (
          <Badge
            size="xs"
            radius="sm"
            style={{ position: 'absolute', top: -6, right: -10, background: tint, color: 'var(--monty-surface)', textTransform: 'none', fontWeight: 600 }}
          >
            скоро
          </Badge>
        )}
      </Box>
      <Text fz={12} fw={500} ta="center" lh={1.2} lineClamp={1} maw="100%">
        {title}
      </Text>
    </UnstyledButton>
  );
}

/** A catalog entry as a tile: navigates, or opens the "coming soon" sheet. */
export function CatalogTile({ service, onSoon }: { service: ServiceDef; onSoon: (s: ServiceDef) => void }) {
  const navigate = useNavigate();
  return (
    <ServiceTile
      title={service.title}
      icon={service.icon}
      tint={service.tint}
      soon={service.comingSoon}
      onClick={() => (service.comingSoon ? onSoon(service) : navigate(service.to!))}
    />
  );
}
