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

// 7 场景 tab keys
export type SceneType =
  | "product_video"    // 产品展示
  | "talking_head"     // 人物讲解
  | "oral_broadcast"   // 口播视频（纯语音讲解）
  | "main_image"       // 商品主图
  | "detail_page"      // 详情页
  | "viral_clone"      // 爆款复刻
  | "livestream_clip"; // 引流直播间

export type StyleType = "简约白底" | "场景化" | "促销风" | "轻奢感" | "渐变色" | "自然清新";

export type PlatformType = "淘宝800×800" | "拼多多750×1000" | "自定义";

// 口播视频 - 数字人形象
export type AvatarType = "photo_avatar" | "video_clone" | "model_female_01" | "model_female_02" | "model_male_01" | "model_foreign_01";

// 口播视频 - 情感TTS
export type EmotionType = "joyful" | "professional" | "urgent" | "gentle" | "exciting" | "calm" | "warm";

// 带货视频 - 产品动态化模式
export type ProductVideoMode = "rotate_360" | "closeup" | "feature_demo" | "lifestyle" | "unboxing";

// 引流直播间 - 模式
export type LivestreamMode = "highlight_clip" | "preview_teaser" | "countdown";

export interface ScriptSegment {
  key: string;
  label: string;
  content: string;
  enabled?: boolean;
}

export interface GenerateRequest {
  task_id?: string;
  scene_type: SceneType;
  images: string[];
  selling_points: string;
  style: string;
  platform: string;
  output_types: OutputType[];
  // 多模态输入
  reference_video_url?: string;
  reference_link?: string;
  audio_url?: string;
  // Detail page config
  detail_modules?: string[];
  detail_style?: string;
  // Video config
  video_duration?: number;
  video_style?: string;
  voice_option?: string;
  voice_emotion?: EmotionType;
  scene_count?: number;
  // 口播视频 config
  script_segments?: ScriptSegment[];
  avatar_type?: AvatarType;
  target_language?: string;
  // 带货视频 config
  product_video_mode?: ProductVideoMode;
  quality_enhance_category?: string;
  // 人物讲解 config
  presenter_style?: string;
  presenter_role?: string;
  // 爆款复刻
  clone_task_id?: string;
  clone_scene_style?: string;
  // 引流直播间
  livestream_mode?: LivestreamMode;
  livestream_url?: string;
  [key: string]: any;
}

export interface GenerateResponse {
  task_id: string;
}

// ===== Task =====
export type TaskStatus = "pending" | "processing" | "analyzing" | "analyzed" | "success" | "failed";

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
  poster_url?: string;
}

export interface TaskResults {
  main_images: MainImageResult[];
  detail_pages: DetailPageModule[];
  video: VideoResult | null;
  error?: string;
}

export interface Task {
  id: string;
  task_type?: string;
  scene_type?: SceneType;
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
  task_type?: string;
  scene_type?: SceneType;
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

// ===== Link Parsing =====
export interface ParseLinkRequest {
  url: string;
}

export interface ParseLinkResponse {
  title: string;
  images: string[];
  description: string;
  price?: string;
  video_url?: string;
}

// ===== Script Generation =====
export interface GenerateScriptRequest {
  product_info: string;
  style: "selling" | "storytelling" | "urgent" | "educational";
  duration: number;
  language?: string;
}

export interface GenerateScriptResponse {
  segments: ScriptSegment[];
  full_text: string;
}
