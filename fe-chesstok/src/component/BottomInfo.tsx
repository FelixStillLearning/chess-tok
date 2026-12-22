import React, { useState } from 'react';
import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  RotateCcw,
  Music,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { MoveEvaluation } from '../types';

interface BottomInfoProps {
  whitePlayer: string;
  whiteElo?: string | null;
  blackPlayer: string;
  blackElo?: string | null;
  result: string;
  title: string;
  subtitle: string;
  caption: string;
  hashtags: string[];
  soundTitle: string;
  currentPly: number;
  totalPlies: number;
  currentMove: MoveEvaluation | null;
  isPlaying: boolean;
  speed: number;
  onTogglePlay: () => void;
  onStepPrev: () => void;
  onStepNext: () => void;
  onReset: () => void;
  onChangeSpeed: (newSpeed: number) => void;
  onScrubPly: (ply: number) => void;
}

export const BottomInfo: React.FC<BottomInfoProps> = ({
  whitePlayer,
  whiteElo,
  blackPlayer,
  blackElo,
  result,
  title,
  caption,
  hashtags,
  soundTitle,
  currentPly,
  totalPlies,
  currentMove,
  isPlaying,
  speed,
  onTogglePlay,
  onStepPrev,
  onStepNext,
  onReset,
  onChangeSpeed,
  onScrubPly,
}) => {
  const [isExpanded, setIsExpanded] = useState(false);

  const speeds = [0.5, 1, 1.5, 2];

  const cycleSpeed = () => {
    const idx = speeds.indexOf(speed);
    const nextIdx = (idx + 1) % speeds.length;
    onChangeSpeed(speeds[nextIdx]);
  };

  return (
    <div
      onWheel={(e) => { if (e.currentTarget.scrollHeight > e.currentTarget.clientHeight) e.stopPropagation(); }}
      onTouchStart={(e) => { if (e.currentTarget.scrollHeight > e.currentTarget.clientHeight) e.stopPropagation(); }}
      className="w-full shrink-0 max-h-[33dvh] overflow-y-auto text-white z-20 select-none pb-2 pt-1 px-3">
      {/* Move Playback & Scrubbing Controller */}
      <div className="bg-black/60 backdrop-blur-md rounded-2xl p-2.5 mb-2.5 border border-white/10 shadow-lg">
        {/* Scrubber slider */}
        <div className="flex items-center gap-2 mb-2">
          <span className="text-[10px] font-mono font-bold text-neutral-400 w-8 text-right">
            {currentPly}
          </span>
          <input
            type="range"
            min={0}
            max={Math.max(0, totalPlies - 1)}
            value={currentPly}
            onChange={(e) => onScrubPly(parseInt(e.target.value, 10))}
            className="w-full h-1.5 bg-neutral-700 rounded-lg appearance-none cursor-pointer accent-cyan-400"
          />
          <span className="text-[10px] font-mono font-bold text-neutral-400 w-8">
            {totalPlies}
          </span>
        </div>

        {/* Buttons toolbar */}
        <div className="flex items-center justify-between">
          {/* Current Move Pill */}
          <div className="flex min-w-0 items-center gap-1.5 px-2 py-1 bg-white/10 rounded-full">
            <span className="text-xs font-bold text-cyan-300 font-mono">
              {currentMove ? `${currentMove.move_number}.${currentMove.color === 'white' ? '' : '..'}${currentMove.san}` : 'Start'}
            </span>
            {currentMove?.classification && (
              <span className="truncate text-[10px] font-black uppercase text-amber-300">
                {currentMove.classification}
              </span>
            )}
          </div>

          {/* Transport Controls */}
          <div className="flex items-center gap-1 sm:gap-2">
            <button
              onClick={onReset}
              className="p-1.5 rounded-full hover:bg-white/10 active:scale-90 transition-all text-neutral-300"
              title="Reset to Start"
            >
              <RotateCcw className="w-4 h-4" />
            </button>
            <button
              onClick={onStepPrev}
              disabled={currentPly <= 0}
              className="p-1.5 rounded-full hover:bg-white/10 active:scale-90 transition-all text-neutral-200 disabled:opacity-30"
              title="Previous Move"
            >
              <SkipBack className="w-4 h-4" />
            </button>
            <button
              onClick={onTogglePlay}
              className="p-2 rounded-full bg-cyan-500 text-black font-bold hover:bg-cyan-400 active:scale-90 transition-all shadow-md shadow-cyan-500/40"
              title={isPlaying ? 'Pause' : 'Play'}
            >
              {isPlaying ? <Pause className="w-4 h-4 fill-black" /> : <Play className="w-4 h-4 fill-black ml-0.5" />}
            </button>
            <button
              onClick={onStepNext}
              disabled={currentPly >= totalPlies - 1}
              className="p-1.5 rounded-full hover:bg-white/10 active:scale-90 transition-all text-neutral-200 disabled:opacity-30"
              title="Next Move"
            >
              <SkipForward className="w-4 h-4" />
            </button>
          </div>

          {/* Speed Toggle */}
          <button
            onClick={cycleSpeed}
            className="px-2 py-1 rounded-full bg-white/10 hover:bg-white/20 active:scale-95 transition-all text-[11px] font-mono font-bold text-neutral-200"
          >
            {speed}x
          </button>
        </div>
      </div>

      {/* Players Header */}
      <div className="flex items-center gap-2 mb-1">
        <div className="flex max-w-full items-center gap-1.5 bg-white/10 backdrop-blur-sm px-2.5 py-1 rounded-full border border-white/10">
          <span className="w-2.5 h-2.5 rounded-full bg-white shadow-sm inline-block" />
          <span className="text-xs font-bold text-white tracking-tight truncate max-w-[120px]">
            {whitePlayer} {whiteElo ? `(${whiteElo})` : ''}
          </span>
          <span className="text-xs font-bold text-neutral-400">vs</span>
          <span className="w-2.5 h-2.5 rounded-full bg-neutral-900 border border-neutral-600 inline-block" />
          <span className="text-xs font-bold text-white tracking-tight truncate max-w-[120px]">
            {blackPlayer} {blackElo ? `(${blackElo})` : ''}
          </span>
          <span className="text-[10px] font-extrabold px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 ml-1">
            {result}
          </span>
        </div>
      </div>

      {/* Reel Title */}
      <h2 className="text-sm break-words font-extrabold tracking-tight text-white drop-shadow mb-0.5">
        {title}
      </h2>

      {/* Caption & Hashtags */}
      <div className="text-xs text-neutral-300 leading-snug drop-shadow">
        <p className={isExpanded ? '' : 'line-clamp-2'}>
          {caption}
        </p>
        {caption.length > 80 && (
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="text-xs font-semibold text-neutral-400 hover:text-white flex items-center gap-0.5 mt-0.5"
          >
            {isExpanded ? 'Less' : 'More'}
            {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          </button>
        )}
      </div>

      {/* Hashtags */}
      <div className="flex flex-wrap gap-1.5 mt-1.5">
        {hashtags.map((tag, i) => (
          <span
            key={i}
            className="text-[11px] font-bold text-cyan-400 hover:underline cursor-pointer"
          >
            {tag}
          </span>
        ))}
      </div>

      {/* Audio Track Marquee */}
      <div className="flex items-center gap-2 mt-2 opacity-80 text-[11px] font-medium text-neutral-300">
        <Music className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
        <span className="truncate">{soundTitle}</span>
      </div>
    </div>
  );
};
