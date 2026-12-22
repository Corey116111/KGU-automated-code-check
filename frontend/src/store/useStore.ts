import { create } from 'zustand';
import type { Profile } from '../types';

export const useStore = create<Profile & {change: (profile: Profile) => void}>((set) => ({
  student: localStorage.getItem('student') || 'u1',
  group: localStorage.getItem('group') || '23-ИСбо-1',
  change: profile => {
    localStorage.setItem('student', profile.student);
    localStorage.setItem('group', profile.group);
    set(profile);
  },
}));
