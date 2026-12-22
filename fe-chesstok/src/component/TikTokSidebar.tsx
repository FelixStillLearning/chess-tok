import React, { useState } from 'react';
import {
  Heart,
  MessageCircle,
  Bookmark,
  Share2,
  RefreshCw,
  BarChart3,
  Volume2,
  VolumeX,
  Swords,
  CheckCircle,
} from 'lucide-react';
import { sounds } from '../services/audio';

interface TikTokSidebarProps {
  likesCount: number;
  commentsCount: number;
  bookmarksCount: number;
  isLiked: boolean;
  isBookmarked: boolean;
  authorAvatar: string;
  authorName: string;
  soundTitle: string;
  puzzleMode?: boolean;
  isInteractive: boolean;
  onToggleLike: () => void;
  onToggleBookmark: () => void;
  onOpenComments: () => void;
  onOpenAnalysis: () => void;
  onFlipBoard: () => void;
  onToggleInteractive: () => void;
  onShare: () => void;
}

export const TikTokSidebar: React.FC<TikTokSidebarProps> = ({
  likesCount,
  commentsCount,
  bookmarksCount,
  isLiked,
  isBookmarked,
  authorAvatar,
  authorName,
  puzzleMode = false,
  isInteractive,
  onToggleLike,
  onToggleBookmark,
  onOpenComments,
  onOpenAnalysis,
  onFlipBoard,
  onToggleInteractive,
  onShare,
}) => {
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [isFollowing, setIsFollowing] = useState(false);

  const toggleSound = () => {
    const next = !soundEnabled;
    setSoundEnabled(next);
    sounds.enabled = next;
    if (next) sounds.playMove();
  };

  const formatCount = (n: number) => {
    if (n >= 1000000) return `${(n / 1000000).toFixed(1)}M`;
    if (n >= 1000) return `${(n / 1000).toFixed(1)}K`;
    return n.toString();
  };

  return (
    <div className="reel-actions flex flex-col items-center justify-between h-full max-h-[570px] text-white z-20 select-none">
      {/* Creator Profile Avatar */}
      <div className="relative group cursor-pointer mb-2">
        <div className="w-10 h-10 rounded-full p-0.5 bg-gradient-to-tr from-cyan-400 via-pink-500 to-amber-300">
          <img
            src={authorAvatar}
            alt={authorName}
            className="w-full h-full rounded-full object-cover"
          />
        </div>
        {!isFollowing && (
          <button
            onClick={() => setIsFollowing(true)}
            className="absolute -bottom-1.5 left-1/2 -translate-x-1/2 w-5 h-5 bg-rose-500 rounded-full flex items-center justify-center text-white text-xs font-bold shadow-md hover:scale-110 active:scale-95 transition-transform"
          >
            +
          </button>
        )}
      </div>

      {/* Like Button */}
      <div className="flex flex-col items-center">
        <button
          onClick={onToggleLike}
          className="p-1.5 rounded-full bg-black/40 backdrop-blur-md hover:bg-black/60 active:scale-75 transition-all duration-200"
        >
          <Heart
            className={`w-6 h-6 transition-colors ${
              isLiked ? 'fill-rose-500 text-rose-500 heart-glow animate-bounce-short' : 'text-white'
            }`}
          />
        </button>
        <span className="text-xs font-semibold tracking-tight drop-shadow">
          {formatCount(likesCount)}
        </span>
      </div>

      {/* Comments Button */}
      <div className="flex flex-col items-center">
        <button
          onClick={onOpenComments}
          className="p-1.5 rounded-full bg-black/40 backdrop-blur-md hover:bg-black/60 active:scale-75 transition-all"
        >
          <MessageCircle className="w-6 h-6 text-white" />
        </button>
        <span className="text-xs font-semibold tracking-tight drop-shadow">
          {formatCount(commentsCount)}
        </span>
      </div>

      {/* Bookmark Button */}
      <div className="flex flex-col items-center">
        <button
          onClick={onToggleBookmark}
          className="p-1.5 rounded-full bg-black/40 backdrop-blur-md hover:bg-black/60 active:scale-75 transition-all"
        >
          <Bookmark
            className={`w-6 h-6 transition-colors ${
              isBookmarked ? 'fill-amber-400 text-amber-400' : 'text-white'
            }`}
          />
        </button>
        <span className="text-xs font-semibold tracking-tight drop-shadow">
          {formatCount(bookmarksCount)}
        </span>
      </div>

      {/* Share Button */}
      <div className="flex flex-col items-center">
        <button
          onClick={onShare}
          title="Share"
          className="p-1.5 rounded-full bg-black/40 backdrop-blur-md hover:bg-black/60 active:scale-75 transition-all"
        >
          <Share2 className="w-6 h-6 text-white" />
        </button>
        <span className="action-label text-[11px] font-medium drop-shadow">Share</span>
      </div>

      {/* Interactive Guess/Solve Toggle */}
      {puzzleMode && (
        <div className="flex flex-col items-center">
          <button
            aria-label={isInteractive ? 'Stop solving' : 'Solve puzzle'}
            onClick={onToggleInteractive}
            className={`p-1.5 rounded-full backdrop-blur-md transition-all active:scale-75 ${
              isInteractive ? 'bg-cyan-500 text-black shadow-lg shadow-cyan-500/50' : 'bg-black/40 text-white'
            }`}
          >
            {isInteractive ? <CheckCircle className="w-6 h-6" /> : <Swords className="w-6 h-6" />}
          </button>
          <span className="action-label text-[10px] font-bold text-cyan-300">
            {isInteractive ? 'Playing' : 'Solve'}
          </span>
        </div>
      )}

      {/* Flip Board Button */}
      <div className="flex flex-col items-center">
        <button
          onClick={onFlipBoard}
          className="p-1.5 rounded-full bg-black/40 backdrop-blur-md hover:bg-black/60 active:scale-75 transition-all"
          title="Flip Board"
        >
          <RefreshCw className="w-6 h-6 text-white" />
        </button>
        <span className="action-label text-[10px] font-medium opacity-80">Flip</span>
      </div>

      {/* Full Analysis Button */}
      <div className="flex flex-col items-center">
        <button
          onClick={onOpenAnalysis}
          className="p-1.5 rounded-full bg-gradient-to-tr from-cyan-600 to-indigo-600 shadow-lg shadow-cyan-500/30 active:scale-75 transition-all"
          title="Engine Review"
        >
          <BarChart3 className="w-6 h-6 text-white" />
        </button>
        <span className="action-label text-[10px] font-bold text-cyan-300">Review</span>
      </div>

      {/* Spinning Vinyl Record Sound Icon */}
      <button title="Toggle sound" className="shrink-0" onClick={toggleSound}>
        <div
          className={`w-9 h-9 rounded-full bg-neutral-900 border-4 border-neutral-800 flex items-center justify-center shadow-xl ${
            soundEnabled ? 'animate-spin-slow' : 'opacity-60'
          }`}
        >
          <div className="w-4 h-4 rounded-full bg-gradient-to-tr from-rose-500 to-cyan-400 flex items-center justify-center">
            {soundEnabled ? (
              <Volume2 className="w-2.5 h-2.5 text-white" />
            ) : (
              <VolumeX className="w-2.5 h-2.5 text-white" />
            )}
          </div>
        </div>
      </button>
    </div>
  );
};
