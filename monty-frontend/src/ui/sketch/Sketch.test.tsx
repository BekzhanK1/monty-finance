import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MantineProvider } from '@mantine/core';
import type { ReactNode } from 'react';
import { SketchCircle } from './SketchCircle';
import { SketchFrame } from './SketchFrame';
import { SketchProgress } from './SketchProgress';
import { SketchRing } from './SketchRing';

const wrap = (ui: ReactNode) => render(<MantineProvider>{ui}</MantineProvider>);

describe('sketch primitives', () => {
  it('reports progress to assistive tech, clamped to 0–100', () => {
    wrap(<SketchProgress value={137.4} label="Потрачено бюджета" />);
    const bar = screen.getByRole('progressbar', { name: 'Потрачено бюджета' });
    expect(bar).toHaveAttribute('aria-valuenow', '100');
  });

  it('keeps the circled content readable', () => {
    wrap(<SketchCircle>−4 200 ₸</SketchCircle>);
    expect(screen.getByText('−4 200 ₸')).toBeInTheDocument();
  });

  it('labels the ring and shows its centre', () => {
    wrap(<SketchRing size={56} value={64} color="var(--monty-accent)" label="База: потрачено 64%">64%</SketchRing>);
    expect(screen.getByRole('img', { name: 'База: потрачено 64%' })).toHaveTextContent('64%');
  });

  it('draws the ring as a pencil track and two marker passes', () => {
    const { container } = wrap(<SketchRing size={40} value={50} color="red" label="x" />);
    expect(container.querySelectorAll('path').length).toBe(3);
  });

  it('boils as three alternating drawings, and stays one drawing when still', () => {
    const boil = wrap(<SketchFrame size={{ width: 80, height: 40 }} motion="boil" />);
    expect(boil.container.querySelectorAll('.monty-boil > g').length).toBe(3);
    boil.unmount();
    const still = wrap(<SketchFrame size={{ width: 80, height: 40 }} />);
    expect(still.container.querySelector('.monty-boil')).toBeNull();
    expect(still.container.querySelectorAll('path').length).toBe(2);
  });
});
