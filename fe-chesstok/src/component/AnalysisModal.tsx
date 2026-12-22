import React from 'react';
import { X, Sparkles, AlertTriangle, AlertOctagon, Star, Trophy, Copy, CheckCheck } from 'lucide-react';
import { GameAccuracy, KeyMoment, MoveEvaluation } from '../types';

interface AnalysisModalProps {
  analysisSource?: 'stockfish' | 'material' | 'unknown';
  isOpen: boolean;
  onClose: () => void;
  whitePlayer: string;
  blackPlayer: string;
  result: string;
  accuracy?: GameAccuracy | null;
  keyMoments: KeyMoment[];
  moves: MoveEvaluation[];
  onSelectPly: (ply: number) => void;
}

export const AnalysisModal: React.FC<AnalysisModalProps> = ({
  isOpen,
  analysisSource,
  onClose,
  whitePlayer,
  blackPlayer,
  accuracy,
  keyMoments,
  moves,
  onSelectPly,
}) => {
  const [copyStatus, setCopyStatus] = React.useState<'idle' | 'copied' | 'failed'>('idle');

  if (!isOpen) return null;

  const copyPgn = async () => {
    const fen = moves[0]?.fen_before;
    const setup = fen ? `[SetUp "1"]\n[FEN "${fen}"]\n\n` : '';
    const pgnText = moves.map((m) => `${m.color === 'white' ? `${m.move_number}. ` : ''}${m.san}`).join(' ');
    try {
      await navigator.clipboard.writeText(setup + pgnText);
      setCopyStatus('copied');
    } catch {
      setCopyStatus('failed');
    }
    setTimeout(() => setCopyStatus('idle'), 2000);
  };

  const whiteCounts = accuracy?.white_counts;
  const blackCounts = accuracy?.black_counts;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md">
      <div className="w-full max-w-lg bg-neutral-900 border border-white/10 rounded-3xl shadow-2xl overflow-hidden max-h-[85vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-white/10 shrink-0 bg-neutral-950">
          <div className="flex items-center gap-2">
            <Trophy className="w-5 h-5 text-amber-400" />
            <h3 className="text-base font-extrabold text-white tracking-wide">
              {analysisSource === 'stockfish' ? 'Stockfish Game Review' : analysisSource === 'material' ? 'Material-only review' : 'Game review · engine unknown'}
            </h3>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-full hover:bg-white/10 text-neutral-400 hover:text-white transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto space-y-6 custom-scrollbar">
          {/* Accuracy Cards */}
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-neutral-800/80 border border-white/10 rounded-2xl p-4 flex flex-col items-center">
              <span className="text-xs font-bold text-neutral-400 mb-1 truncate max-w-full">
                {whitePlayer} (White)
              </span>
              <span className="text-3xl font-black text-white font-mono">
                {accuracy?.white == null ? '—' : `${accuracy.white}%`}
              </span>
              <span className="text-[10px] uppercase font-bold text-emerald-400 mt-1">
                Accuracy
              </span>
            </div>

            <div className="bg-neutral-800/80 border border-white/10 rounded-2xl p-4 flex flex-col items-center">
              <span className="text-xs font-bold text-neutral-400 mb-1 truncate max-w-full">
                {blackPlayer} (Black)
              </span>
              <span className="text-3xl font-black text-white font-mono">
                {accuracy?.black == null ? '—' : `${accuracy.black}%`}
              </span>
              <span className="text-[10px] uppercase font-bold text-cyan-400 mt-1">
                Accuracy
              </span>
            </div>
          </div>

          {/* Move Classification Breakdown */}
          {whiteCounts && blackCounts && (
            <div className="bg-neutral-950/60 border border-white/10 rounded-2xl p-4">
              <h4 className="text-xs font-bold uppercase text-neutral-400 tracking-wider mb-3">
                Move Classifications
              </h4>
              <div className="space-y-2 text-xs">
                <div className="flex items-center justify-between py-1 border-b border-white/5">
                  <span className="flex items-center gap-1.5 font-bold text-cyan-400">
                    <Sparkles className="w-3.5 h-3.5" /> Brilliant (!!)
                  </span>
                  <div className="flex gap-6 font-mono font-bold">
                    <span className="text-white">{whiteCounts.brilliant}</span>
                    <span className="text-neutral-400">{blackCounts.brilliant}</span>
                  </div>
                </div>

                <div className="flex items-center justify-between py-1 border-b border-white/5">
                  <span className="flex items-center gap-1.5 font-bold text-emerald-400">
                    <Star className="w-3.5 h-3.5 fill-emerald-400" /> Best (⭐)
                  </span>
                  <div className="flex gap-6 font-mono font-bold">
                    <span className="text-white">{whiteCounts.best}</span>
                    <span className="text-neutral-400">{blackCounts.best}</span>
                  </div>
                </div>

                <div className="flex items-center justify-between py-1 border-b border-white/5">
                  <span className="flex items-center gap-1.5 font-bold text-amber-400">
                    <AlertTriangle className="w-3.5 h-3.5" /> Mistake (?)
                  </span>
                  <div className="flex gap-6 font-mono font-bold">
                    <span className="text-white">{whiteCounts.mistake}</span>
                    <span className="text-neutral-400">{blackCounts.mistake}</span>
                  </div>
                </div>

                <div className="flex items-center justify-between py-1">
                  <span className="flex items-center gap-1.5 font-bold text-rose-500">
                    <AlertOctagon className="w-3.5 h-3.5" /> Blunder (??)
                  </span>
                  <div className="flex gap-6 font-mono font-bold">
                    <span className="text-white">{whiteCounts.blunder}</span>
                    <span className="text-neutral-400">{blackCounts.blunder}</span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Key Moments */}
          {keyMoments.length > 0 && (
            <div>
              <h4 className="text-xs font-bold uppercase text-neutral-400 tracking-wider mb-3">
                Key Turning Points
              </h4>
              <div className="space-y-2.5">
                {keyMoments.map((km, i) => (
                  <div
                    key={i}
                    onClick={() => {
                      onSelectPly(km.ply);
                      onClose();
                    }}
                    className="p-3 bg-neutral-800/70 hover:bg-neutral-800 border border-white/10 rounded-xl cursor-pointer transition-all group"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-black text-amber-300">
                        {km.title}
                      </span>
                      <span className="text-[10px] font-mono text-neutral-400 group-hover:text-white transition-colors">
                        Jump to move &rarr;
                      </span>
                    </div>
                    <p className="text-[11px] text-neutral-300 mt-1">
                      {km.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Export PGN Button */}
          <button
            onClick={copyPgn}
            className="w-full py-3 bg-neutral-800 hover:bg-neutral-700 text-white font-bold text-xs rounded-xl flex items-center justify-center gap-2 border border-white/10 transition-colors"
          >
            {copyStatus === 'copied' ? <CheckCheck className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
            <span>{copyStatus === 'copied' ? 'PGN Copied to Clipboard!' : copyStatus === 'failed' ? 'Copy failed. Try again.' : 'Copy Game PGN'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
