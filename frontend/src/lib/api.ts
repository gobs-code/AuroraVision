import axios from "axios";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
});

// Attach token to every request
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// Handle 401 errors
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

// Auth APIs
export const authAPI = {
  login: (phone: string, password: string) =>
    api.post("/api/auth/login", { phone, password }),
  register: (phone: string, password: string, nickname?: string) =>
    api.post("/api/auth/register", { phone, password, nickname }),
  getMe: () => api.get("/api/auth/me"),
};

// Upload API
export const uploadAPI = {
  upload: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return api.post("/api/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
};

// Generate API
export const generateAPI = {
  create: (data: {
    images: string[];
    selling_points: string;
    style: string;
    platform: string;
    output_types: string[];
  }) => api.post("/api/generate", data),
  getTask: (taskId: string) => api.get(`/api/tasks/${taskId}`),
};

// History API
export const historyAPI = {
  list: (page = 1, pageSize = 20) =>
    api.get("/api/history", { params: { page, page_size: pageSize } }),
};

// Editor API
export const editorAPI = {
  save: (data: { image_data: string; task_id: string; original_image_url?: string }) =>
    api.post("/api/editor/save", data),
};

export default api;
