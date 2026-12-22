import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import App from './app';
import * as api from './services/api';
import { FeedReel } from './types';

vi.mock('./services/api', () => ({
  fetchFeed: vi.fn(),
  fetchHealth: vi.fn(),
  toggleLike: vi.fn(),
  toggleBookmark: vi.fn(),
  postComment: vi.fn(),
  startBackgroundImport: vi.fn(),
  fetchImportJob: vi.fn(),
  importChessCom: vi.fn(),
  importLichess: vi.fn(),
}));

const makePuzzleReel = (): FeedReel => ({
  id: 'reel_puzzle_smothered',
  title: 'GUESS THE MOVE: Back-Rank Mate! ⚡',
  subtitle: 'Interactive Tactical Challenge',
  caption: 'Find the mate!',
  hashtags: ['#puzzle'],
  category: 'tactics',
  sound_title: 'Chill',
  author_name: 'Tactics Trainer',
  author_avatar: 'https://example.com/avatar.png',
  white_player: 'Tactics Master',
  black_player: 'Opponent',
  result: '1-0',
  likes_count: 0,
  comments_count: 0,
  bookmarks_count: 0,
  is_liked: false,
  is_bookmarked: false,
  moves: [
    {
      ply: 0,
      move_number: 1,
      color: 'white',
      san: 'e4',
      uci: 'e2e4',
      fen_before: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
      fen_after: 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1',
      score_cp: 20,
      mate_in: null,
      win_chance_white: 52,
      best_move_san: 'e4',
      best_move_uci: 'e2e4',
      classification: 'best',
      is_sacrifice: false,
      commentary: null,
    },
  ],
  key_moments: [],
  puzzle_mode: true,
  puzzle_fen: '6k1/5ppp/8/8/8/8/4QPPP/5NK1 w - - 0 1',
  puzzle_solution_moves: ['e2e8'],
  puzzle_hint: 'Look for a direct back-rank strike!',
  comments: [],
});

describe('App', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.history.replaceState(null, '', '/');
    vi.mocked(api.fetchHealth).mockResolvedValue({
      status: 'healthy',
      app: 'ChessTok API',
      stockfish_path: '/usr/bin/stockfish',
      engine_active: true,
      feed_count: 1,
    });
  });

  afterEach(() => {
    cleanup();
  });

  it('renders empty state when feed returns no reels', async () => {
    vi.mocked(api.fetchFeed).mockResolvedValue([]);
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText('No reels in this category yet')).toBeTruthy();
    });
  });

  it('renders puzzle_fen position instead of moves[0] in puzzle mode', async () => {
    vi.mocked(api.fetchFeed).mockResolvedValue([makePuzzleReel()]);
    const { container } = render(<App />);
    await waitFor(() => {
      expect(screen.getByText('GUESS THE MOVE: Back-Rank Mate! ⚡')).toBeTruthy();
    });
    // puzzle_fen has 10 pieces (6k1/5ppp/8/8/8/8/4QPPP/5NK1), whereas moves[0] has 32 pieces.
    const pieces = container.querySelectorAll('svg[viewBox="0 0 45 45"]');
    expect(pieces.length).toBe(10);
  });

  it('shows warning banner when Stockfish engine is unavailable', async () => {
    vi.mocked(api.fetchHealth).mockResolvedValue({
      status: 'healthy',
      app: 'ChessTok API',
      stockfish_path: null,
      engine_active: false,
      feed_count: 0,
    });
    vi.mocked(api.fetchFeed).mockResolvedValue([]);
    render(<App />);
    await waitFor(() => {
      expect(screen.getByRole('alert').textContent).toContain('Stockfish unavailable');
    });
  });

  it('navigates reels with wheel/swipe/keyboard and opens/shares per-reel URL', async () => {
    const reel1: FeedReel = { ...makePuzzleReel(), id: 'reel_one', title: 'First Reel', puzzle_mode: false };
    const reel2: FeedReel = { ...makePuzzleReel(), id: 'reel_two', title: 'Second Reel', puzzle_mode: false };
    vi.mocked(api.fetchFeed).mockResolvedValue([reel1, reel2]);
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    window.history.replaceState(null, '', '/?reel=reel_two');
    render(<App />);

    // Opens directly to reel_two from URL
    await waitFor(() => {
      expect(screen.getByText('Second Reel')).toBeTruthy();
    });

    // Wheel up goes back to reel_one
    fireEvent.wheel(screen.getByTestId('feed-viewport'), { deltaY: -80 });
    await waitFor(() => {
      expect(screen.getByText('First Reel')).toBeTruthy();
    });
    expect(window.location.search).toContain('reel=reel_one');

    // Touch swipe up goes to reel_two
    const viewport = screen.getByTestId('feed-viewport');
    fireEvent.touchStart(viewport, { touches: [{ clientY: 300 }] });
    fireEvent.touchEnd(viewport, { changedTouches: [{ clientY: 150 }] });
    await waitFor(() => {
      expect(screen.getByText('Second Reel')).toBeTruthy();
    });

    // Share copies per-reel URL
    fireEvent.click(screen.getByTitle('Share'));
    expect(writeText).toHaveBeenCalledWith(expect.stringContaining('?reel=reel_two'));
  });

  it('runs background import with progress and refreshes feed on completion', async () => {
    vi.mocked(api.fetchFeed).mockResolvedValue([]);
    vi.mocked(api.startBackgroundImport).mockResolvedValue({
      job_id: 'job_123',
      status: 'running',
      progress: 50,
      current_ply: 2,
      total_plies: 4,
      reel_ids: [],
      error: null,
    });
    vi.mocked(api.fetchImportJob).mockResolvedValue({
      job_id: 'job_123',
      status: 'completed',
      progress: 100,
      current_ply: 4,
      total_plies: 4,
      reel_ids: ['user_1_km_3'],
      error: null,
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByText('Import Game')).toBeTruthy();
    });

    fireEvent.click(screen.getByText('Import Game'));
    const textarea = screen.getByPlaceholderText(/1\. e4 e5/);
    fireEvent.change(textarea, { target: { value: '1. e4 e5 2. Nf3 Nc6 1-0' } });
    fireEvent.click(screen.getByText('Analyze & Create Reel'));

    await waitFor(() => {
      expect(api.startBackgroundImport).toHaveBeenCalledWith('1. e4 e5 2. Nf3 Nc6 1-0', 10);
      expect(api.fetchImportJob).toHaveBeenCalledWith('job_123');
    });
    await waitFor(() => {
      expect(vi.mocked(api.fetchFeed).mock.calls.length).toBeGreaterThanOrEqual(2);
    });
  });
});
