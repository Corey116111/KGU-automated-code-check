import { create } from 'zustand';
import type { Profile } from '../types';

export const useStore = create<{profile: Profile | null | undefined}>(() => ({profile: undefined}));

// Only mounted inside the authenticated routes.
export function useProfile() {
  const profile = useStore(s => s.profile);
  if (!profile) throw new Error('Войдите в систему');
  return profile;
}
