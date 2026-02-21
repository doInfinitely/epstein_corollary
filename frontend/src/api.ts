import { ContentItem, Account, Stats } from './types';

const API_BASE = '/api';

export async function fetchContent(filters?: {
  platform?: string;
  content_type?: string;
  min_relevance?: number;
}): Promise<ContentItem[]> {
  const params = new URLSearchParams();
  if (filters?.platform) params.set('platform', filters.platform);
  if (filters?.content_type) params.set('content_type', filters.content_type);
  if (filters?.min_relevance) params.set('min_relevance', String(filters.min_relevance));
  
  const response = await fetch(`${API_BASE}/content/?${params}`);
  if (!response.ok) throw new Error('Failed to fetch content');
  return response.json();
}

export async function fetchStats(): Promise<Stats> {
  const response = await fetch(`${API_BASE}/content/stats`);
  if (!response.ok) throw new Error('Failed to fetch stats');
  return response.json();
}

export async function fetchAccounts(): Promise<Account[]> {
  const response = await fetch(`${API_BASE}/accounts/`);
  if (!response.ok) throw new Error('Failed to fetch accounts');
  return response.json();
}

export async function disconnectAccount(platform: string): Promise<void> {
  const response = await fetch(`${API_BASE}/accounts/${platform}`, {
    method: 'DELETE'
  });
  if (!response.ok) throw new Error('Failed to disconnect account');
}

export async function postReply(externalId: string, text: string): Promise<{
  success: boolean;
  message: string;
  reply_url: string | null;
}> {
  const response = await fetch(`${API_BASE}/reply/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ external_id: externalId, text })
  });
  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to post reply');
  }
  return response.json();
}

export function getYouTubeAuthUrl(): string {
  return `${API_BASE}/auth/youtube`;
}

export function getRedditAuthUrl(): string {
  return `${API_BASE}/auth/reddit`;
}
