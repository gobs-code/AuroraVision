import axios, { type AxiosInstance } from "axios";
import type {
  LoginRequest,
  RegisterRequest,
  SendCodeRequest,
  SmsLoginRequest,
  MessageResponse,
  TokenResponse,
  UploadResponse,
  GenerateRequest,
  GenerateResponse,
  Task,
  HistoryListResponse,
  SaveEditRequest,
  SaveEditResponse,
  User,
} from "../types";

/**
 * Create a configured API client.
 * Each platform (Web, Mini Program, Mobile) calls this with their own baseURL and token retrieval.
 */
export function createAPIClient(options: {
  baseURL: string;
  getToken: () => string | null;
  onUnauthorized?: () => void;
}): APIClient {
  const instance = axios.create({
    baseURL: options.baseURL,
    timeout: 60000,
  });

  instance.interceptors.request.use((config) => {
    const token = options.getToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  });

  instance.interceptors.response.use(
    (res) => res,
    (err) => {
      if (err.response?.status === 401 && options.onUnauthorized) {
        options.onUnauthorized();
      }
      return Promise.reject(err);
    }
  );

  return new APIClient(instance);
}

export class APIClient {
  public http: AxiosInstance;
  constructor(http: AxiosInstance) { this.http = http; }

  // Generic request helpers
  async post<T = any>(url: string, data?: any): Promise<T> {
    const res = await this.http.post<T>(`/api${url}`, data);
    return res.data;
  }

  async get<T = any>(url: string, params?: any): Promise<T> {
    const res = await this.http.get<T>(`/api${url}`, params ? { params } : undefined);
    return res.data;
  }

  // Auth
  async login(data: LoginRequest): Promise<TokenResponse> {
    const res = await this.http.post<TokenResponse>("/api/auth/login", data);
    return res.data;
  }

  async register(data: RegisterRequest): Promise<TokenResponse> {
    const res = await this.http.post<TokenResponse>("/api/auth/register", data);
    return res.data;
  }

  async sendCode(data: SendCodeRequest): Promise<MessageResponse> {
    const res = await this.http.post<MessageResponse>("/api/auth/send-code", data);
    return res.data;
  }

  async smsLogin(data: SmsLoginRequest): Promise<TokenResponse> {
    const res = await this.http.post<TokenResponse>("/api/auth/sms-login", data);
    return res.data;
  }

  async getMe(): Promise<User> {
    const res = await this.http.get<User>("/api/auth/me");
    return res.data;
  }

  // Upload
  async upload(file: File | Blob, filename?: string): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append("file", file, filename);
    const res = await this.http.post<UploadResponse>("/api/upload", formData);
    return res.data;
  }

  // Generate
  async createTask(data: GenerateRequest): Promise<GenerateResponse> {
    const res = await this.http.post<GenerateResponse>("/api/generate", data);
    return res.data;
  }

  async getTask(taskId: string): Promise<Task> {
    const res = await this.http.get<Task>(`/api/tasks/${taskId}`);
    return res.data;
  }

  // Analyze
  async analyzeImage(imageUrls: string[], mode?: string): Promise<{ selling_points: string; category: string; product_name: string; script_segments?: Record<string, string> }> {
    const body: Record<string, unknown> = { image_urls: imageUrls };
    if (mode) body.mode = mode;
    const res = await this.http.post<{ selling_points: string; category: string; product_name: string; script_segments?: Record<string, string> }>("/api/analyze-image", body);
    return res.data;
  }

  // History
  async getHistory(page = 1, pageSize = 20, search?: string, outputType?: string): Promise<HistoryListResponse> {
    const res = await this.http.get<HistoryListResponse>("/api/history", {
      params: { page, page_size: pageSize, ...(search ? { search } : {}), ...(outputType ? { output_type: outputType } : {}) },
    });
    return res.data;
  }

  // Editor
  async saveEdit(data: SaveEditRequest): Promise<SaveEditResponse> {
    const res = await this.http.post<SaveEditResponse>("/api/editor/save", data);
    return res.data;
  }

  // Video Clone
  async analyzeVideo(data: { video_url?: string; upload_id?: string; task_id?: string }): Promise<{ task_id: string; message: string }> {
    const res = await this.http.post<{ task_id: string; message: string }>("/api/video-clone/analyze", data);
    return res.data;
  }

  async getCloneAnalysis(taskId: string): Promise<any> {
    const res = await this.http.get(`/api/video-clone/analyze/${taskId}`);
    return res.data;
  }

  async cloneGenerate(data: { task_id: string; shot_ids?: number[]; product_images?: string[]; product_info?: string; scene_style?: string }): Promise<{ task_id: string; credits_cost: number; message: string }> {
    const res = await this.http.post<{ task_id: string; credits_cost: number; message: string }>("/api/video-clone/generate", data);
    return res.data;
  }

  // Upload video
  async uploadVideo(file: File | Blob, filename?: string): Promise<UploadResponse & { type: string }> {
    const formData = new FormData();
    formData.append("file", file, filename);
    const res = await this.http.post<UploadResponse & { type: string }>("/api/upload-video", formData);
    return res.data;
  }
}
