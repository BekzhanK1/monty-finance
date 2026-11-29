import type { ItemCategory, ItemColor, Season } from './types';

export const CATEGORY_LABELS: Record<ItemCategory, string> = {
  top: 'Верх',
  bottom: 'Низ',
  dress: 'Платья',
  outerwear: 'Верхняя одежда',
  shoes: 'Обувь',
  bag: 'Сумки',
  accessory: 'Аксессуары',
  other: 'Другое',
};

export const COLOR_LABELS: Record<ItemColor, string> = {
  black: 'Чёрный',
  white: 'Белый',
  gray: 'Серый',
  beige: 'Бежевый',
  brown: 'Коричневый',
  red: 'Красный',
  pink: 'Розовый',
  orange: 'Оранжевый',
  yellow: 'Жёлтый',
  green: 'Зелёный',
  blue: 'Синий',
  navy: 'Тёмно-синий',
  purple: 'Фиолетовый',
  multicolor: 'Разноцветный',
};

export const SEASON_LABELS: Record<Season, string> = {
  spring: 'Весна',
  summer: 'Лето',
  autumn: 'Осень',
  winter: 'Зима',
};

export const CATEGORIES = Object.keys(CATEGORY_LABELS) as ItemCategory[];
export const COLORS = Object.keys(COLOR_LABELS) as ItemColor[];
export const SEASONS = Object.keys(SEASON_LABELS) as Season[];
