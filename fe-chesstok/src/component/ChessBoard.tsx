import React, { useState, useEffect } from 'react';
import { Chess, Square } from 'chess.js';
import { ChessPiece } from './PieceIcons';
import { MoveClassification } from '../types';
import { Sparkles, AlertOctagon, Star, Check, AlertTriangle, X } from 'lucide-react';

interface ChessBoardProps {
  fen: string;
  isFlipped?: boolean;
  lastMove?: { from: string; to: string } | null;
  classification?: MoveClassification | null;
  isInteractive?: boolean;
  onUserMove?: (from: string, to: string) => void;
  solutionMove?: string | null;
  onSolved?: () => void;
}

const FILES = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'];
const RANKS = ['8', '7', '6', '5', '4', '3', '2', '1'];

export const ChessBoard: React.FC<ChessBoardProps> = ({
  fen,
  isFlipped = false,
  lastMove = null,
  classification = null,
  isInteractive = false,
  onUserMove,
  solutionMove,
  onSolved,
}) => {
  const [chess, setChess] = useState<Chess>(() => new Chess(fen));
  const [selectedSquare, setSelectedSquare] = useState<Square | null>(null);
  const [legalMoves, setLegalMoves] = useState<Square[]>([]);

  useEffect(() => {
    try {
      const c = new Chess(fen);
      setChess(c);
      setSelectedSquare(null);
      setLegalMoves([]);
    } catch (e) {
      console.error('Invalid FEN loaded:', fen);
    }
  }, [fen]);

  const files = isFlipped ? [...FILES].reverse() : FILES;
  const ranks = isFlipped ? [...RANKS].reverse() : RANKS;

  const handleSquareClick = (square: Square) => {
    if (!isInteractive) return;

    // If square already selected, try to move
    if (selectedSquare) {
      if (selectedSquare === square) {
        setSelectedSquare(null);
        setLegalMoves([]);
        return;
      }

      // Check if move is legal
      try {
        const moveAttempt = chess.move({
          from: selectedSquare,
          to: square,
          promotion: 'q',
        });

        if (moveAttempt) {
          if (onUserMove) {
            onUserMove(selectedSquare, square);
          }
          if (solutionMove && moveAttempt.lan === solutionMove) {
            if (onSolved) onSolved();
          }
          setSelectedSquare(null);
          setLegalMoves([]);
          return;
        }
      } catch (err) {
        // illegal move
      }
    }

    // Select piece
    const piece = chess.get(square);
    if (piece && piece.color === chess.turn()) {
      setSelectedSquare(square);
      const moves = chess.moves({ square, verbose: true }).map((m) => m.to as Square);
      setLegalMoves(moves);
    } else {
      setSelectedSquare(null);
      setLegalMoves([]);
    }
  };

  const getBadgeConfig = () => {
    if (!classification) return null;
    switch (classification) {
      case 'brilliant':
        return {
          text: '!! BRILLIANT',
          icon: <Sparkles className="w-4 h-4 text-cyan-300 animate-pulse" />,
          bg: 'bg-cyan-500/90 text-cyan-950 border-cyan-300',
        };
      case 'great':
        return {
          text: '! GREAT FIND',
          icon: <Sparkles className="w-4 h-4 text-sky-200" />,
          bg: 'bg-sky-500/90 text-sky-950 border-sky-300',
        };
      case 'best':
        return {
          text: '⭐ BEST MOVE',
          icon: <Star className="w-4 h-4 text-emerald-950 fill-emerald-950" />,
          bg: 'bg-emerald-400/90 text-emerald-950 border-emerald-300',
        };
      case 'excellent':
        return {
          text: '✓ EXCELLENT',
          icon: <Check className="w-4 h-4 text-emerald-950" />,
          bg: 'bg-emerald-300/90 text-emerald-950 border-emerald-200',
        };
      case 'blunder':
        return {
          text: '?? BLUNDER',
          icon: <AlertOctagon className="w-4 h-4 text-white" />,
          bg: 'bg-rose-600/95 text-white border-rose-400',
        };
      case 'mistake':
        return {
          text: '? MISTAKE',
          icon: <AlertTriangle className="w-4 h-4 text-amber-950" />,
          bg: 'bg-amber-400/95 text-amber-950 border-amber-300',
        };
      case 'inaccuracy':
        return {
          text: '?! INACCURACY',
          icon: <AlertTriangle className="w-4 h-4 text-yellow-950" />,
          bg: 'bg-yellow-300/90 text-yellow-950 border-yellow-200',
        };
      case 'miss':
        return {
          text: '✕ MISSED WIN',
          icon: <X className="w-4 h-4 text-purple-950" />,
          bg: 'bg-purple-300/95 text-purple-950 border-purple-200',
        };
      default:
        return null;
    }
  };

  const badge = getBadgeConfig();

  // Find checked king
  let checkedKingSquare: Square | null = null;
  if (chess.inCheck()) {
    const turnColor = chess.turn();
    for (const r of RANKS) {
      for (const f of FILES) {
        const sq = `${f}${r}` as Square;
        const p = chess.get(sq);
        if (p && p.type === 'k' && p.color === turnColor) {
          checkedKingSquare = sq;
          break;
        }
      }
      if (checkedKingSquare) break;
    }
  }

  return (
    <div className="relative w-full aspect-square max-w-[440px] mx-auto select-none rounded-xl overflow-hidden shadow-2xl border-2 border-white/10">
      {/* Floating Animated Classification Badge */}
      {badge && (
        <div className="absolute top-3 left-1/2 -translate-x-1/2 z-30 pointer-events-none animate-badge-pop">
          <div
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full font-black text-xs tracking-wider shadow-2xl border ${badge.bg}`}
          >
            {badge.icon}
            <span>{badge.text}</span>
          </div>
        </div>
      )}

      {/* 8x8 Board Grid */}
      <div className="w-full h-full grid grid-cols-8 grid-rows-8">
        {ranks.map((rank, rankIdx) =>
          files.map((file, fileIdx) => {
            const square = `${file}${rank}` as Square;
            const isLight = (rankIdx + fileIdx) % 2 === 0;
            const piece = chess.get(square);
            const isSelected = selectedSquare === square;
            const isLastMove = lastMove && (lastMove.from === square || lastMove.to === square);
            const isCheckedKing = checkedKingSquare === square;
            const isLegalTarget = legalMoves.includes(square);

            let bgColor = isLight ? 'bg-[#ebecd0]' : 'bg-[#739552]';
            if (isLastMove) {
              bgColor = isLight ? 'bg-[#f5f682]' : 'bg-[#b9ca43]';
            }
            if (isSelected) {
              bgColor = 'bg-[#eed742]';
            }

            return (
              <div
                key={square}
                onClick={() => handleSquareClick(square)}
                className={`relative flex items-center justify-center cursor-pointer transition-colors ${bgColor}`}
              >
                {/* Coordinates (rank on left edge, file on bottom edge) */}
                {fileIdx === 0 && (
                  <span
                    className={`absolute top-0.5 left-0.5 text-[9px] font-bold ${
                      isLight ? 'text-[#739552]' : 'text-[#ebecd0]'
                    }`}
                  >
                    {rank}
                  </span>
                )}
                {rankIdx === 7 && (
                  <span
                    className={`absolute bottom-0.5 right-0.5 text-[9px] font-bold ${
                      isLight ? 'text-[#739552]' : 'text-[#ebecd0]'
                    }`}
                  >
                    {file}
                  </span>
                )}

                {/* Checked King Red Pulse */}
                {isCheckedKing && (
                  <div className="absolute inset-0 bg-red-600/60 rounded-full animate-ping pointer-events-none" />
                )}

                {/* Legal Move Marker Dot / Ring */}
                {isLegalTarget && (
                  <div
                    className={`absolute z-20 pointer-events-none ${
                      piece
                        ? 'inset-0 border-4 border-black/30 rounded-full'
                        : 'w-3.5 h-3.5 bg-black/30 rounded-full'
                    }`}
                  />
                )}

                {/* Chess Piece SVG */}
                {piece && (
                  <div className="relative z-10 w-[84%] h-[84%] flex items-center justify-center transition-transform active:scale-95">
                    <ChessPiece type={piece.type} color={piece.color} />
                  </div>
                )}
              </div>
            );
          }),
        )}
      </div>
    </div>
  );
};
