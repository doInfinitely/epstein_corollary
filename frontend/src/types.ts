export interface ContentItem {
  id: number;
  platform: 'youtube' | 'reddit';
  content_type: 'video' | 'youtube_comment' | 'post' | 'reddit_comment';
  external_id: string;
  parent_id: string | null;
  title: string | null;
  body: string | null;
  author: string | null;
  author_url: string | null;
  url: string;
  thumbnail_url: string | null;
  score: number;
  reply_count: number;
  view_count: number;
  relevance_score: number;
  relevance_reason: string | null;
  published_at: string | null;
}

export interface Account {
  platform: string;
  username: string | null;
  connected: boolean;
  connected_at: string | null;
}

export interface Stats {
  by_type: Record<string, number>;
  by_platform: Record<string, number>;
  total: number;
}
