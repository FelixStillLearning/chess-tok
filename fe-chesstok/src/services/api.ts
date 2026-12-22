import { FeedReel, Comment, GameAnalysis, UserGameImport } from '../types';

const API_BASE = '/api';

export interface HealthStatus {
  status: string;
  app: string;
  stockfish_path: string | null;
  engine_active: boolean;
  feed_count: number;
}

export async function fetchHealth(): Promise<HealthStatus> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) {
    throw new Error(`Failed to fetch health: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchFeed(category?: string): Promise<FeedReel[]> {
  const url = category && category !== 'all' ? `${API_BASE}/feed?category=${category}` : `${API_BASE}/feed`;
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`Failed to fetch feed: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchReel(reelId: string): Promise<FeedReel> {
  const res = await fetch(`${API_BASE}/feed/${reelId}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch reel: ${res.statusText}`);
  }
  return res.json();
}

export async function toggleLike(reelId: string): Promise<{ game_id: string; is_liked: boolean; likes_count: number }> {
  const res = await fetch(`${API_BASE}/feed/${reelId}/like`, { method: 'POST' });
  if (!res.ok) {
    throw new Error('Failed to toggle like');
  }
  return res.json();
}

export async function toggleBookmark(reelId: string): Promise<{ game_id: string; is_bookmarked: boolean; bookmarks_count: number }> {
  const res = await fetch(`${API_BASE}/feed/${reelId}/bookmark`, { method: 'POST' });
  if (!res.ok) {
    throw new Error('Failed to toggle bookmark');
  }
  return res.json();
}

export async function fetchComments(reelId: string): Promise<Comment[]> {
  const res = await fetch(`${API_BASE}/feed/${reelId}/comments`);
  if (!res.ok) {
    throw new Error('Failed to fetch comments');
  }
  return res.json();
}

export async function postComment(reelId: string, author: string, text: string): Promise<Comment> {
  const res = await fetch(`${API_BASE}/feed/${reelId}/comments`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ author, text }),
  });
  if (!res.ok) {
    throw new Error('Failed to post comment');
  }
  return res.json();
}

export async function analyzePGN(pgn: string, depth = 10, createReel = true): Promise<GameAnalysis> {
  const res = await fetch(`${API_BASE}/analyze/pgn`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pgn, depth, create_reel: createReel }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to analyze PGN');
  }
  return res.json();
}

export async function analyzeFEN(fen: string, depth = 12): Promise<Record<string, unknown>> {
  const res = await fetch(`${API_BASE}/analyze/fen`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ fen, depth }),
  });
  if (!res.ok) {
    throw new Error('Failed to analyze FEN');
  }
  return res.json();
}

export async function importChessCom(username: string): Promise<UserGameImport[]> {
  const res = await fetch(`${API_BASE}/import/chesscom/${encodeURIComponent(username)}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to import from Chess.com');
  }
  return res.json();
}

export async function importLichess(username: string): Promise<UserGameImport[]> {
  const res = await fetch(`${API_BASE}/import/lichess/${encodeURIComponent(username)}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to import from Lichess');
  }
  return res.json();
}

export interface ImportJobStatus {
  job_id: string;
  status: 'queued' | 'running' | 'completed' | 'failed';
  progress: number;
  current_ply: number;
  total_plies: number;
  reel_ids: string[];
  error: string | null;
}

export async function startBackgroundImport(pgn: string, depth = 10): Promise<ImportJobStatus> {
  const res = await fetch(`${API_BASE}/import/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pgn, depth, create_reel: true }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to start background analysis');
  }
  return res.json();
}

export async function fetchImportJob(jobId: string): Promise<ImportJobStatus> {
  const res = await fetch(`${API_BASE}/import/jobs/${jobId}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to fetch import job status');
  }
  return res.json();
}
