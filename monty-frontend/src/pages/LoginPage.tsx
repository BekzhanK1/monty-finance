import { useEffect } from 'react';
import { Box, Button, Stack, Text, Title } from '@mantine/core';
import { Monty } from '../brand/monty';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { LoadingScreen } from '../components/LoadingScreen';

const DEV_BYPASS_AUTH = import.meta.env.VITE_DEV_BYPASS_AUTH === 'true';

export function LoginPage() {
  const navigate = useNavigate();
  // A button in the bot opens a specific screen: come back to it after signing in.
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/';
  const { login, isLoading, isReady, error, isAuthenticated } = useAuth();

  useEffect(() => {
    if (isAuthenticated) {
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, navigate, from]);

  if (!isReady) {
    return <LoadingScreen />;
  }

  return (
    <Stack
      h="100dvh"
      px="lg"
      gap={0}
      justify="space-between"
      align="center"
      style={{
        background: 'var(--monty-bg)',
        paddingTop: 'max(24px, env(safe-area-inset-top, 0px))',
        paddingBottom: 'max(24px, env(safe-area-inset-bottom, 0px))',
      }}
    >
      <span aria-hidden />

      <Stack align="center" gap="lg">
        <Box style={{ position: 'relative', display: 'grid', placeItems: 'center' }}>
          {/* soft halo so the pearl planet stands out on light themes */}
          <Box
            aria-hidden
            style={{
              position: 'absolute',
              width: 260,
              height: 260,
              borderRadius: '50%',
              background: 'radial-gradient(circle, var(--monty-accent-soft) 0%, transparent 70%)',
            }}
          />
          <Monty mood="happy" size={220} label="Монти приветствует вас" style={{ position: 'relative' }} />
        </Box>
        <Stack gap={6} align="center">
          <Title order={1} fz={34} fw={800} ta="center" lh={1.1}>Монти</Title>
          <Text ta="center" maw={300} style={{ color: 'var(--monty-hint)', textWrap: 'balance' }}>
            Семейный помощник на каждый день
          </Text>
        </Stack>
      </Stack>

      <Stack gap="sm" w="100%" maw={340}>
        {error && (
          <Text size="sm" ta="center" style={{ color: 'var(--monty-destructive)' }}>
            {error}
          </Text>
        )}
        <Button size="lg" radius="xl" fullWidth onClick={login} loading={isLoading}>
          {DEV_BYPASS_AUTH ? 'Войти (dev, user #1)' : 'Войти через Telegram'}
        </Button>
      </Stack>
    </Stack>
  );
}
