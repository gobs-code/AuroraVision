import { create } from "zustand";
import type { User } from "../types";

// ===== Auth Store =====
interface AuthState {
  user: User | null;
  token: string | null;
  setAuth: (user: User, token: string) => void;
  logout: () => void;
  updateCredits: (credits: number) => void;
}

/**
 * Create auth store.
 * Each platform provides its own persist methods (localStorage, AsyncStorage, etc.)
 */
export function createAuthStore(persist: {
  getToken: () => string | null;
  getUser: () => User | null;
  setToken: (token: string) => void;
  setUser: (user: User) => void;
  clear: () => void;
}) {
  return create<AuthState>((set) => ({
    user: persist.getUser(),
    token: persist.getToken(),
    setAuth: (user, token) => {
      persist.setToken(token);
      persist.setUser(user);
      set({ user, token });
    },
    logout: () => {
      persist.clear();
      set({ user: null, token: null });
    },
    updateCredits: (credits) =>
      set((state) => {
        if (state.user) {
          const updated = { ...state.user, credits };
          persist.setUser(updated);
          return { user: updated };
        }
        return {};
      }),
  }));
}

export type AuthStore = ReturnType<typeof createAuthStore>;
