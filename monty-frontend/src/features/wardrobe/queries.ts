import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { wardrobeApi } from './api';
import { blobToDataUrl, rotateClockwise } from './image';
import type { ItemDraft, OutfitInput, WardrobeItem } from './types';

export const wardrobeKeys = {
  all: ['wardrobe'] as const,
  items: () => [...wardrobeKeys.all, 'items'] as const,
  photo: (id: number, version: string) => [...wardrobeKeys.all, 'photo', id, version] as const,
  suggestion: (id: number) => [...wardrobeKeys.all, 'suggestion', id] as const,
  outfits: () => [...wardrobeKeys.all, 'outfits'] as const,
};

const PHOTO_CACHE_MS = 30 * 60_000;

export const useItems = () => useQuery({ queryKey: wardrobeKeys.items(), queryFn: wardrobeApi.items });

export const useOutfits = () => useQuery({ queryKey: wardrobeKeys.outfits(), queryFn: wardrobeApi.outfits });

/** A photo version never changes, so each one is fetched once and kept as a data URL. */
export const useItemPhoto = (id: number, version: string) => useQuery({
  queryKey: wardrobeKeys.photo(id, version),
  queryFn: async () => blobToDataUrl(await wardrobeApi.photo(id, version)),
  staleTime: Infinity,
  gcTime: PHOTO_CACHE_MS,
});

/** Read-only AI guess (a paid call): asked once per item, never retried automatically. */
export const useTagSuggestion = (id: number, enabled: boolean) => useQuery({
  queryKey: wardrobeKeys.suggestion(id),
  queryFn: () => wardrobeApi.suggestTags(id),
  enabled,
  staleTime: Infinity,
  retry: false,
});

export function useCreateItem() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: wardrobeApi.createItem,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: wardrobeKeys.items() }),
  });
}

/** Item edits also change how outfits render them. */
function useItemsAndOutfitsMutation<TArgs, TResult>(fn: (args: TArgs) => Promise<TResult>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => Promise.all([
      queryClient.invalidateQueries({ queryKey: wardrobeKeys.items() }),
      queryClient.invalidateQueries({ queryKey: wardrobeKeys.outfits() }),
    ]),
  });
}

export const useUpdateItem = () =>
  useItemsAndOutfitsMutation(({ id, body }: { id: number; body: ItemDraft }) => wardrobeApi.updateItem(id, body));

export const useDeleteItem = () => useItemsAndOutfitsMutation(wardrobeApi.deleteItem);

/** Rotate 90° clockwise in the browser and upload the result as the item's new photo. */
export const useRotatePhoto = () => useItemsAndOutfitsMutation(async (item: Pick<WardrobeItem, 'id' | 'photo_version'>) => {
  const rotated = await rotateClockwise(await wardrobeApi.photo(item.id, item.photo_version));
  return wardrobeApi.replacePhoto(item.id, rotated);
});

function useOutfitMutation<TArgs, TResult>(fn: (args: TArgs) => Promise<TResult>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: wardrobeKeys.outfits() }),
  });
}

export const useCreateOutfit = () => useOutfitMutation(wardrobeApi.createOutfit);

export const useUpdateOutfit = () =>
  useOutfitMutation(({ id, body }: { id: number; body: OutfitInput }) => wardrobeApi.updateOutfit(id, body));

export const useDeleteOutfit = () => useOutfitMutation(wardrobeApi.deleteOutfit);
