import { useEffect, useRef, useState } from 'react';
import { getWebApp, paintTelegramChrome, supports } from './telegram';

/** Telegram's light/dark scheme, live; `undefined` outside Telegram (Mantine then follows the OS). */
export function useTelegramColorScheme(): 'light' | 'dark' | undefined {
  const [scheme, setScheme] = useState(() => getWebApp()?.colorScheme);
  useEffect(() => {
    const webApp = getWebApp();
    if (!webApp) return;
    const update = () => setScheme(webApp.colorScheme);
    webApp.onEvent('themeChanged', update);
    return () => webApp.offEvent('themeChanged', update);
  }, []);
  return scheme;
}

/**
 * Keep Telegram's chrome the colour of our paper. Runs after Mantine has applied the scheme,
 * then reads --monty-bg so the colour lives only in tokens.css.
 */
export function useTelegramChrome(scheme: 'light' | 'dark' | undefined) {
  useEffect(() => {
    if (!getWebApp()) return;
    const frame = requestAnimationFrame(() => {
      const bg = getComputedStyle(document.documentElement).getPropertyValue('--monty-bg').trim();
      paintTelegramChrome(bg);
    });
    return () => cancelAnimationFrame(frame);
  }, [scheme]);
}

/**
 * Show Telegram's native back button while mounted; `null` hides it.
 * Returns whether the native button is in use, so screens can skip their own.
 */
export function useTelegramBackButton(onBack: (() => void) | null): boolean {
  const handlerRef = useRef(onBack);
  useEffect(() => {
    handlerRef.current = onBack;
  }, [onBack]);
  const enabled = onBack !== null;
  const available = getWebApp() !== null && supports('6.1');

  useEffect(() => {
    const webApp = getWebApp();
    if (!webApp || !supports('6.1') || !enabled) return;
    const click = () => handlerRef.current?.();
    webApp.BackButton.onClick(click);
    webApp.BackButton.show();
    return () => {
      webApp.BackButton.offClick(click);
      webApp.BackButton.hide();
    };
  }, [enabled]);

  return available && enabled;
}
