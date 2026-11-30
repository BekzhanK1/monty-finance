export type ItemCategory = 'top' | 'bottom' | 'dress' | 'outerwear' | 'shoes' | 'bag' | 'accessory' | 'other';

export type ItemColor =
  | 'black' | 'white' | 'gray' | 'beige' | 'brown' | 'red' | 'pink'
  | 'orange' | 'yellow' | 'green' | 'blue' | 'navy' | 'purple' | 'multicolor';

export type Season = 'spring' | 'summer' | 'autumn' | 'winter';

/** Background removal: queued, cut out, failed, or the owner chose the original. */
export type CutoutState = 'pending' | 'done' | 'failed' | 'off';

export interface WardrobeItem {
  id: number;
  name: string | null;
  category: ItemCategory;
  color: ItemColor | null;
  seasons: Season[];
  brand: string | null;
  /** Changes when the photo is replaced (rotation); part of the photo cache key. */
  photo_version: string;
  cutout: CutoutState;
  created_at: string;
  updated_at: string;
}

/** Editable fields of an item; also the PATCH body. */
export interface ItemDraft {
  name: string | null;
  category: ItemCategory;
  color: ItemColor | null;
  seasons: Season[];
  brand: string | null;
}

export interface TagSuggestion {
  name: string | null;
  category: ItemCategory | null;
  color: ItemColor | null;
  seasons: Season[];
}

export interface Outfit {
  id: number;
  name: string;
  items: WardrobeItem[];
  created_at: string;
  updated_at: string;
}

export interface OutfitInput {
  name: string;
  item_ids: number[];
}
