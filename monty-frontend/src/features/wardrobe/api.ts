import api from '../../services/http';
import type { ItemDraft, Outfit, OutfitInput, TagSuggestion, WardrobeItem } from './types';

const get = async <T,>(url: string) => (await api.get<T>(url)).data;
const post = async <T,>(url: string, body?: object) => (await api.post<T>(url, body ?? {})).data;
const patch = async <T,>(url: string, body: object) => (await api.patch<T>(url, body)).data;
const del = async (url: string) => { await api.delete(url); };

export const wardrobeApi = {
  items: () => get<WardrobeItem[]>('/wardrobe/items'),
  createItem: async (photo: Blob) => {
    const form = new FormData();
    form.append('photo', photo, 'photo.jpg');
    // The shared client defaults to JSON, which would serialize FormData as JSON.
    const { data } = await api.post<WardrobeItem>('/wardrobe/items', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60_000,
    });
    return data;
  },
  updateItem: (id: number, body: ItemDraft) => patch<WardrobeItem>(`/wardrobe/items/${id}`, body),
  deleteItem: (id: number) => del(`/wardrobe/items/${id}`),
  // Photos need the Bearer token, so they come as blobs rather than <img src>.
  photo: async (id: number) => (await api.get<Blob>(`/wardrobe/items/${id}/photo`, { responseType: 'blob' })).data,
  suggestTags: (id: number) => post<TagSuggestion>(`/wardrobe/items/${id}/suggest-tags`),
  outfits: () => get<Outfit[]>('/wardrobe/outfits'),
  createOutfit: (body: OutfitInput) => post<Outfit>('/wardrobe/outfits', body),
  updateOutfit: (id: number, body: OutfitInput) => patch<Outfit>(`/wardrobe/outfits/${id}`, body),
  deleteOutfit: (id: number) => del(`/wardrobe/outfits/${id}`),
};
