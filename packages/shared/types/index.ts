// ===== User =====
export interface User {
  id: string;
  phone: string;
  nickname: string;
  avatar: string;
  credits: number;
}

export interface LoginRequest {
  phone: string;
  password: string;
}

export interface SendCodeRequest {
  phone: string;
}

export interface SmsLoginRequest {
  phone: string;
  code: string;
}

export interface MessageResponse {
  success: boolean;
  message: string;
}

export interface RegisterRequest {
  phone: string;
  password: string;
  nickname?: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

// ===== Upload =====
export interface UploadResponse {
  file_id: string;
  url: string;
  filename: string;
}

// ===== Generate =====
export type OutputType = "main_image" | "detail_page" | "video";

export type StyleType = "简约白底" | "场景化" | "促销风" | "轻奢感";

export type PlatformType = "淘宝800×800" | "拼多多750×1000" | "自定义";

export interface GenerateRequest {
  task_id?: string;
  images: string[];
  selling_points: string;
  style: string;
  platform: string;
  output_types: OutputType[];
  [key: string]: any;
}

export interface GenerateResponse {
  task_id: string;
}

// ===== Task =====
export type TaskStatus = "pending" | "processing" | "success" | "failed";

export interface MainImageResult {
  scheme_name: string;
  style: string;
  description: string;
  text_overlay: string;
  url: string;
  original_url?: string;
}

export interface DetailPageModule {
  type: "hero" | "selling_point" | "params" | "scene";
  title: string;
  text_content?: string;
  image_url?: string;
  params?: Array<{ name: string; value: string }>;
}

export interface VideoScene {
  scene_id: number;
  image_index: number;
  effect: string;
  text: string;
  voiceover: string;
  duration: number;
}

export interface VideoResult {
  status: string;
  message: string;
  script: {
    total_duration: number;
    scenes: VideoScene[];
  };
  video_url: string;
}

export interface TaskResults {
  main_images: MainImageResult[];
  detail_pages: DetailPageModule[];
  video: VideoResult | null;
}

export interface Task {
  id: string;
  status: TaskStatus;
  progress: number;
  progress_text?: string;
  input_images: string[];
  selling_points: string;
  style: string;
  platform: string;
  output_types: OutputType[];
  results: TaskResults;
  credits_cost: number;
  created_at: string;
  completed_at: string | null;
}

// ===== History =====
export interface HistoryItem {
  id: string;
  status: TaskStatus;
  selling_points: string;
  style: string;
  platform: string;
  output_types: OutputType[];
  credits_cost: number;
  created_at: string;
  completed_at: string | null;
  thumbnail: string | null;
}

export interface HistoryListResponse {
  items: HistoryItem[];
  total: number;
  page: number;
  page_size: number;
}

// ===== WebSocket =====
export interface WSProgressMessage {
  progress: number;
  message: string;
  status?: TaskStatus;
}

// ===== Editor =====
export interface SaveEditRequest {
  image_data: string;
  task_id: string;
  original_image_url?: string;
}

export interface SaveEditResponse {
  url: string;
  file_id: string;
}
