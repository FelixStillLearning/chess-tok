import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import App from './app';
import * as api from './services/api';

vi.mock('./services/api', () => ({
  fetchFeed: vi.fn(),
  toggleLike: vi.fn(),
  toggleBookmark: vi.fn(),
  postComment: vi.fn(),
}));

describe('App', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders empty state when feed returns no reels', async () => {
    vi.mocked(api.fetchFeed).mockResolvedValue([]);
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText('No reels in this category yet')).toBeTruthy();
    });
  });
});
