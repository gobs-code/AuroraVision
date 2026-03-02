/**
 * Web-specific API client setup.
 * Uses localStorage for token persistence.
 */
import { createAPIClient } from "@auroravision/shared/api";

export const api = createAPIClient({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "",
  getToken: () => {
    if (typeof window === "undefined") return null;
    return localStorage.getItem("token");
  },
  onUnauthorized: () => {
    if (typeof window !== "undefined") {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.location.href = "/login";
    }
  },
});
