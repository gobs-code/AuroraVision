/**
 * Web-specific auth store.
 * Uses localStorage for persistence.
 */
import { createAuthStore } from "@auroravision/shared/hooks";
import type { User } from "@auroravision/shared/types";

export const useAuthStore = createAuthStore({
  getToken: () => {
    if (typeof window === "undefined") return null;
    return localStorage.getItem("token");
  },
  getUser: () => {
    if (typeof window === "undefined") return null;
    try {
      const s = localStorage.getItem("user");
      return s ? JSON.parse(s) : null;
    } catch {
      return null;
    }
  },
  setToken: (token: string) => localStorage.setItem("token", token),
  setUser: (user: User) => localStorage.setItem("user", JSON.stringify(user)),
  clear: () => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
  },
});
