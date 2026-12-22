import React from 'react';

interface EvalBarProps {
  scoreCp: number | null;
  mateIn: number | null;
  winChanceWhite: number; // 0.0 - 100.0
  isFlipped?: boolean;
}

export const EvalBar: React.FC<EvalBarProps> = ({
  scoreCp,
  mateIn,
  winChanceWhite,
  isFlipped = false,
}) => {
  // Format score text
  let evalText = '—';
  if (mateIn !== null) {
    evalText = mateIn === 0 ? '#' : `M${Math.abs(mateIn)}`;
  } else if (scoreCp !== null) {
    const pawns = (scoreCp / 100).toFixed(1);
    evalText = scoreCp > 0 ? `+${pawns}` : pawns;
  }

  // White percentage: if flipped, Black is on bottom
  const whitePercent = Math.max(5, Math.min(95, winChanceWhite));
  const fillHeight = isFlipped ? 100 - whitePercent : whitePercent;

  return (
    <div className="relative w-7 h-full bg-neutral-900 rounded-full overflow-hidden flex flex-col justify-end border border-white/20 shadow-lg select-none">
      {/* Black's section on top */}
      <div className="absolute inset-0 bg-neutral-900" />

      {/* White's section filling up from bottom */}
      <div
        className="w-full bg-gradient-to-t from-slate-100 to-slate-200 transition-all duration-300 ease-out"
        style={{ height: `${fillHeight}%` }}
      />

      {/* Centered evaluation badge */}
      <div className="absolute inset-x-0 bottom-2 flex flex-col items-center justify-center pointer-events-none z-10">
        <span
          className={`text-[10px] font-mono font-black tracking-tight px-1 py-0.5 rounded shadow ${
            fillHeight > 50 ? 'text-black bg-white/70' : 'text-white bg-black/70'
          }`}
        >
          {evalText}
        </span>
      </div>
    </div>
  );
};
