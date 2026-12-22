export type MoveClassification =
  | 'brilliant'
  | 'great'
  | 'best'
  | 'excellent'
  | 'good'
  | 'inaccuracy'
  | 'mistake'
  | 'blunder'
  | 'miss'
  | 'book';

export interface MoveEvaluation {
  ply: number;
  move_number: number;
  color: 'white' | 'black';
  san: string;
  uci: string;
  fen_before: string;
  fen_after: string;
  score_cp: number | null;
  mate_in: number | null;
  win_chance_white: number;
  best_move_san: string | null;
  best_move_uci: string | null;
  classification: MoveClassification;
  is_sacrifice: boolean;
  commentary: string | null;
}

export interface KeyMoment {
  ply: number;
  move_number: number;
  color: string;
  san: string;
  classification: MoveClassification;
  title: string;
  description: string;
  fen_before: string;
  fen_after: string;
}

export interface PlayerAccuracyCounts {
  brilliant: number;
  great: number;
  best: number;
  excellent: number;
  good: number;
  inaccuracy: number;
  mistake: number;
  blunder: number;
  miss: number;
}

export interface GameAccuracy {
  white: number | null;
  black: number | null;
  white_counts: PlayerAccuracyCounts;
  black_counts: PlayerAccuracyCounts;
}

export interface Comment {
  id: string;
  author: string;
  avatar: string;
  text: string;
  likes: number;
  time_ago: string;
}

export interface FeedReel {
  analysis_source?: 'stockfish' | 'material' | 'unknown';
  id: string;
  title: string;
  subtitle: string;
  caption: string;
  hashtags: string[];
  author_name: string;
  author_avatar: string;
  white_player: string;
  white_elo?: string | null;
  black_player: string;
  black_elo?: string | null;
  result: string;
  category: 'viral' | 'tactics' | 'immortal' | 'blunders' | 'community';
  sound_title: string;
  likes_count: number;
  comments_count: number;
  bookmarks_count: number;
  is_liked: boolean;
  is_bookmarked: boolean;
  moves: MoveEvaluation[];
  key_moments: KeyMoment[];
  accuracy?: GameAccuracy | null;
  puzzle_mode?: boolean;
  puzzle_fen?: string | null;
  puzzle_solution_moves?: string[] | null;
  puzzle_hint?: string | null;
  comments: Comment[];
}

export interface GameAnalysis {
  id: string;
  event: string;
  site: string;
  date: string;
  white: string;
  black: string;
  white_elo?: string | null;
  black_elo?: string | null;
  result: string;
  opening?: string | null;
  accuracy: GameAccuracy;
  moves: MoveEvaluation[];
  key_moments: KeyMoment[];
  pgn: string;
}

export interface UserGameImport {
  url: string;
  pgn: string;
  white: string;
  black: string;
  result: string;
  time_control: string;
  date: string;
}
