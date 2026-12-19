import { createTheme, type MantineColorsTuple } from '@mantine/core';

/*
 * Stock Mantine components tuned to the Monty tokens (see tokens.css).
 * The tuple only feeds Mantine's own shade math; every colour that components
 * actually paint comes from the --monty-* variables.
 */
const persimmon: MantineColorsTuple = [
  '#fbf0ea', '#f5dccf', '#ecbca5', '#e39b7b', '#e58b5e',
  '#d66a40', '#c4572e', '#a84724', '#8c3a1d', '#6f2d16',
];

export const mantineTheme = createTheme({
  fontFamily: 'var(--monty-font-sans)',
  headings: {
    fontFamily: 'var(--monty-font-serif)',
    fontWeight: '600',
  },
  colors: { persimmon },
  primaryColor: 'persimmon',
  primaryShade: { light: 6, dark: 4 },
  defaultRadius: 'md',
  cursorType: 'pointer',
  components: {
    Card: {
      defaultProps: { radius: 'lg', padding: 'md', withBorder: false, shadow: 'none' },
      styles: { root: { backgroundColor: 'var(--monty-surface)' } },
    },
    Button: {
      defaultProps: { radius: 'md' },
      styles: { root: { fontWeight: 600 } },
      // Destructive buttons read red in both themes (Mantine's light red turns grey-pink in dark).
      vars: (_theme: unknown, props: { color?: string; variant?: string }) =>
        props.color === 'red' && props.variant === 'light'
          ? { root: { '--button-color': 'var(--monty-destructive)' } }
          : { root: {} },
    },
    Drawer: {
      styles: {
        content: { backgroundColor: 'var(--monty-surface)' },
        header: { backgroundColor: 'var(--monty-surface)' },
        title: { fontFamily: 'var(--monty-font-serif)', fontWeight: 600 },
      },
    },
    Modal: {
      defaultProps: { radius: 'lg' },
      styles: { title: { fontFamily: 'var(--monty-font-serif)', fontWeight: 600 } },
    },
    TextInput: { defaultProps: { radius: 'md' } },
    // Steppers are 27×20 px targets that get hit by accident; the numeric keyboard is enough.
    NumberInput: { defaultProps: { radius: 'md', hideControls: true } },
    Select: { defaultProps: { radius: 'md' } },
    SegmentedControl: {
      defaultProps: { radius: 'md' },
      styles: {
        root: { background: 'var(--monty-segment-track)' },
        indicator: { background: 'var(--monty-segment-indicator)', boxShadow: 'inset 0 0 0 1.5px var(--monty-accent)' },
      },
    },
    Progress: {
      styles: { root: { background: 'color-mix(in srgb, var(--monty-pencil) 14%, transparent)' } },
    },
  },
});
