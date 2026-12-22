import { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { FeedReel, MoveEvaluation } from './types';
import { fetchFeed, fetchHealth, toggleLike, toggleBookmark, postComment } from './services/api';
import { sounds } from './services/audio';
import { ChessBoard } from './component/ChessBoard';
import { EvalBar } from './component/EvalBar';
import { TikTokSidebar } from './component/TikTokSidebar';
import { BottomInfo } from './component/BottomInfo';
import { HeaderTabs } from './component/HeaderTabs';
import { CommentsDrawer } from './component/CommentsDrawer';
import { AnalysisModal } from './component/AnalysisModal';
import { ImportModal } from './component/ImportModal';
import { ChevronUp, ChevronDown, Sparkles, AlertTriangle } from 'lucide-react';

export default function App() {
  const [feed, setFeed] = useState<FeedReel[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [activeCategory, setActiveCategory] = useState('all');
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);
  const [feedError, setFeedError] = useState<'missing' | 'offline' | null>(null);

  // Reel-specific move state
  const [currentPly, setCurrentPly] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [isFlipped, setIsFlipped] = useState(false);

  // Interactive / puzzle state
  const [isInteractive, setIsInteractive] = useState(false);

  // Modals & drawers
  const [isCommentsOpen, setIsCommentsOpen] = useState(false);
  const [isAnalysisOpen, setIsAnalysisOpen] = useState(false);
  const [isImportOpen, setIsImportOpen] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const [engineActive, setEngineActive] = useState(true);
  const [healthRefresh, setHealthRefresh] = useState(0);

  // Auto-play timer & navigation refs
  const toastTimerRef = useRef<number | undefined>(undefined);
  const playTimerRef = useRef<number | null>(null);
  const touchStartYRef = useRef<number | null>(null);
  const lastWheelNavRef = useRef<number>(0);

  const syncReelUrl = useCallback((reelId: string | undefined) => {
    const url = new URL(window.location.href);
    if (reelId) {
      url.searchParams.set('reel', reelId);
    } else {
      url.searchParams.delete('reel');
    }
    window.history.replaceState(null, '', url.toString());
  }, []);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToastMessage(null), 2500);
  };

  const applyReelDefaults = useCallback((reel: FeedReel | undefined) => {
    setIsPlaying(false);
    if (!reel || !reel.moves || reel.moves.length === 0) {
      setIsInteractive(false);
      setCurrentPly(0);
      return;
    }
    if (reel.puzzle_mode) {
      setIsInteractive(true);
      setCurrentPly(0);
    } else if (reel.key_moments && reel.key_moments.length > 0) {
      setIsInteractive(false);
      const firstKm = reel.key_moments[0];
      setCurrentPly(Math.max(0, firstKm.ply - 1));
    } else {
      setIsInteractive(false);
      setCurrentPly(0);
    }
  }, []);

  const reload = () => {
    setLoading(true);
    setRefresh((n) => n + 1);
  };

  useEffect(() => {
    let cancelled = false;
    fetchHealth()
      .then((health) => {
        if (!cancelled) setEngineActive(health.engine_active);
      })
      .catch(() => {
        if (!cancelled) setEngineActive(false);
      });
    return () => {
      cancelled = true;
    };
  }, [activeCategory, refresh, healthRefresh]);

  useEffect(() => {
    let cancelled = false;
    fetchFeed(activeCategory)
      .then((data) => {
        if (cancelled) return;
        const requestedId = new URLSearchParams(window.location.search).get('reel');
        const idx = requestedId ? data.findIndex((r) => r.id === requestedId) : 0;
        if (idx < 0) {
          setFeed([]);
          setFeedError('missing');
          return;
        }
        setFeedError(null);
        setFeed(data);
        setCurrentIndex(idx);
        applyReelDefaults(data[idx]);
        syncReelUrl(data[idx]?.id);
      })
      .catch(() => {
        if (cancelled) return;
        setFeed([]);
        setFeedError('offline');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [activeCategory, refresh, applyReelDefaults, syncReelUrl]);

  const currentReel = loading ? undefined : feed[currentIndex];

  // Current move object and FEN
  const moves = useMemo(() => currentReel?.moves ?? [], [currentReel]);
  // The counter is the number of plies played. Zero shows the starting position.
  const currentMove = moves[currentPly - 1] ?? null;
  const currentFen = currentMove?.fen_after ?? currentReel?.puzzle_fen ?? moves[0]?.fen_before ??
    'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

  // Trigger sound when move changes
  const playMoveSound = useCallback((move: MoveEvaluation) => {
    if (move.classification === 'brilliant') {
      sounds.playBrilliant();
    } else if (move.classification === 'blunder') {
      sounds.playBlunder();
    } else if (move.san.includes('+') || move.san.includes('#')) {
      sounds.playCheck();
    } else if (move.san.includes('x')) {
      sounds.playCapture();
    } else if (move.san.includes('O-O')) {
      sounds.playCastle();
    } else {
      sounds.playMove();
    }
  }, []);

  // Next move
  const handleStepNext = useCallback(() => {
    if (currentPly < moves.length) {
      playMoveSound(moves[currentPly]);
      setCurrentPly(currentPly + 1);
    }
    if (currentPly + 1 >= moves.length) setIsPlaying(false);
  }, [currentPly, moves, playMoveSound]);

  // Previous move
  const handleStepPrev = useCallback(() => {
    if (currentPly > 0) {
      setCurrentPly(currentPly - 1);
      sounds.playMove();
    }
  }, [currentPly]);

  // Auto-play loop
  useEffect(() => {
    if (isPlaying) {
      const delay = Math.round(1500 / speed);
      playTimerRef.current = window.setTimeout(() => {
        handleStepNext();
      }, delay);
    }
    return () => {
      if (playTimerRef.current) clearTimeout(playTimerRef.current);
    };
  }, [isPlaying, currentPly, speed, handleStepNext]);

  // Switch reels (Next / Prev)
  const handleNextReel = useCallback(() => {
    if (!loading && currentIndex < feed.length - 1) {
      const nextIdx = currentIndex + 1;
      setCurrentIndex(nextIdx);
      applyReelDefaults(feed[nextIdx]);
      syncReelUrl(feed[nextIdx]?.id);
      sounds.playMove();
    }
  }, [currentIndex, feed, loading, applyReelDefaults, syncReelUrl]);

  const handlePrevReel = useCallback(() => {
    if (!loading && currentIndex > 0) {
      const prevIdx = currentIndex - 1;
      setCurrentIndex(prevIdx);
      applyReelDefaults(feed[prevIdx]);
      syncReelUrl(feed[prevIdx]?.id);
      sounds.playMove();
    }
  }, [currentIndex, feed, loading, applyReelDefaults, syncReelUrl]);

  // Keyboard navigation
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (isCommentsOpen || isAnalysisOpen || isImportOpen) return;

      if (e.key === 'ArrowDown') {
        e.preventDefault();
        handleNextReel();
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        handlePrevReel();
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        handleStepNext();
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        handleStepPrev();
      } else if (e.key === ' ') {
        e.preventDefault();
        setIsPlaying((p) => !p);
      } else if (e.key === 'f' || e.key === 'F') {
        setIsFlipped((f) => !f);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [
    handleNextReel,
    handlePrevReel,
    handleStepNext,
    handleStepPrev,
    isCommentsOpen,
    isAnalysisOpen,
    isImportOpen,
  ]);

  // Like & Bookmark toggle handlers
  const handleToggleLike = async () => {
    if (!currentReel) return;
    const prevLiked = currentReel.is_liked;
    const delta = prevLiked ? -1 : 1;
    setFeed((prev) =>
      prev.map((r, i) =>
        i === currentIndex
          ? { ...r, is_liked: !prevLiked, likes_count: r.likes_count + delta }
          : r,
      ),
    );
    try {
      await toggleLike(currentReel.id);
      if (!prevLiked) sounds.playSuccess();
    } catch (e) {
      console.error(e);
    }
  };

  const handleToggleBookmark = async () => {
    if (!currentReel) return;
    const prevBookmarked = currentReel.is_bookmarked;
    const delta = prevBookmarked ? -1 : 1;
    setFeed((prev) =>
      prev.map((r, i) =>
        i === currentIndex
          ? { ...r, is_bookmarked: !prevBookmarked, bookmarks_count: r.bookmarks_count + delta }
          : r,
      ),
    );
    try {
      await toggleBookmark(currentReel.id);
      showToast(prevBookmarked ? 'Removed from bookmarks' : 'Saved to bookmarks!');
    } catch (e) {
      console.error(e);
    }
  };

  // Add comment
  const handleAddComment = async (text: string) => {
    if (!currentReel) return;
    try {
      const comment = await postComment(currentReel.id, 'You', text);
      setFeed((prev) =>
        prev.map((r, i) =>
          i === currentIndex
            ? {
                ...r,
                comments: [comment, ...r.comments],
                comments_count: r.comments_count + 1,
              }
            : r,
        ),
      );
      showToast('Comment posted!');
    } catch (e) {
      console.error(e);
      showToast('Failed to post comment.');
    }
  };

  // Puzzle solved handler
  const handlePuzzleSolved = () => {
    setIsPlaying(false);
    setCurrentPly(1);
    sounds.playSuccess();
    showToast('🎉 Brilliant! Puzzle Solved!');
  };

  // Share handler
  const handleShare = async () => {
    if (!currentReel) return;
    const url = new URL(window.location.href);
    url.searchParams.set('reel', currentReel.id);
    const shareUrl = url.toString();
    try {
      await navigator.clipboard.writeText(shareUrl);
      showToast('Link copied to clipboard!');
    } catch {
      showToast('Copy failed. Copy the link from the address bar.');
    }
  };

  const handleTouchStart = (e: React.TouchEvent<HTMLDivElement>) => {
    if (isCommentsOpen || isAnalysisOpen || isImportOpen) return;
    touchStartYRef.current = e.touches[0]?.clientY ?? null;
  };

  const handleTouchEnd = (e: React.TouchEvent<HTMLDivElement>) => {
    if (isCommentsOpen || isAnalysisOpen || isImportOpen) return;
    const startY = touchStartYRef.current;
    touchStartYRef.current = null;
    const endY = e.changedTouches[0]?.clientY;
    if (startY === null || endY === undefined) return;
    const deltaY = startY - endY;
    if (deltaY > 50) {
      handleNextReel();
    } else if (deltaY < -50) {
      handlePrevReel();
    }
  };

  const handleWheel = (e: React.WheelEvent<HTMLDivElement>) => {
    if (isCommentsOpen || isAnalysisOpen || isImportOpen) return;
    const now = Date.now();
    if (now - lastWheelNavRef.current < 400) return;
    if (e.deltaY > 30) {
      lastWheelNavRef.current = now;
      handleNextReel();
    } else if (e.deltaY < -30) {
      lastWheelNavRef.current = now;
      handlePrevReel();
    }
  };

  return (
    <div className="relative w-screen h-dvh bg-black overflow-hidden flex items-center justify-center">
      {/* Toast Notification */}
      {toastMessage && (
        <div className="absolute top-16 left-1/2 -translate-x-1/2 z-50 bg-neutral-900/90 text-white text-xs font-bold px-4 py-2 rounded-full border border-white/20 shadow-2xl backdrop-blur-md animate-fade-in flex items-center gap-2">
          <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Main Container: TikTok phone viewport aspect ratio */}
      <div
        data-testid="feed-viewport"
        onTouchStart={handleTouchStart}
        onTouchEnd={handleTouchEnd}
        onWheel={handleWheel}
        className="relative w-full max-w-[480px] h-full sm:h-[95vh] sm:rounded-3xl sm:border-4 sm:border-neutral-800 bg-[#0d0d11] overflow-hidden flex flex-col justify-between shadow-2xl"
      >
        {/* Top Header Tabs */}
        <HeaderTabs
          activeTab={activeCategory}
          onSelectTab={(cat) => {
            if (cat === activeCategory) return;
            syncReelUrl(undefined);
            setLoading(true);
            setFeed([]);
            setActiveCategory(cat);
          }}
          onOpenImport={() => setIsImportOpen(true)}
        />

        {!engineActive && (
          <div
            role="alert"
            className="mx-3 shrink-0 z-20 px-3 py-1.5 rounded-xl bg-amber-500/15 border border-amber-500/40 text-amber-200 text-[11px] font-semibold flex items-center gap-2"
          >
            <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
            <span>Stockfish unavailable — game import disabled. Built-in games may use material only.</span>
          </div>
        )}

        {/* Reel Content Area */}
        {loading ? (
          <div className="flex-1 flex flex-col items-center justify-center text-neutral-400 gap-3">
            <div className="w-8 h-8 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin" />
            <span className="text-xs font-semibold">Loading ChessTok Reels...</span>
          </div>
        ) : feedError ? (
          <div role="alert" className="flex-1 flex flex-col items-center justify-center gap-3 text-white text-sm">
            <p>{feedError === 'missing' ? 'Reel not found.' : 'Could not load the feed. Check the backend.'}</p>
            <button
              className="px-4 py-2 bg-cyan-500 text-black text-xs font-bold rounded-xl"
              onClick={() => {
                if (feedError === 'missing') syncReelUrl(undefined);
                reload();
              }}
            >
              {feedError === 'missing' ? 'Open feed' : 'Retry'}
            </button>
          </div>
        ) : !currentReel ? (
          <div className="flex-1 flex flex-col items-center justify-center text-neutral-400 px-6 text-center">
            <p className="text-sm font-bold text-white mb-1">No reels in this category yet</p>
            {engineActive && <p className="text-xs mb-4">Import a game to create your own reel!</p>}
            <button
              onClick={() => setIsImportOpen(true)}
              className="px-4 py-2 bg-cyan-500 text-black text-xs font-bold rounded-xl"
            >
              Import Game
            </button>
          </div>
        ) : (
          <div className="relative flex-1 min-h-0 flex flex-col justify-center px-3 py-1">
            {/* Board and Eval Bar Area */}
            <div className="flex items-center justify-center gap-2 w-full h-full [container-type:size]">
              {/* Vertical Eval Bar */}
              <div className="h-[min(100cqh,280px)] sm:h-[min(100cqh,340px)]">
                <EvalBar
                  scoreCp={currentMove?.score_cp ?? null}
                  mateIn={currentMove?.mate_in ?? null}
                  winChanceWhite={currentMove?.win_chance_white ?? 50.0}
                  isFlipped={isFlipped}
                />
              </div>

              {/* Chess Board */}
              <div className="flex-1 max-w-[min(100cqh,360px)]">
                <ChessBoard
                  fen={currentFen}
                  isFlipped={isFlipped}
                  lastMove={
                    currentMove
                      ? {
                          from: currentMove.uci.slice(0, 2),
                          to: currentMove.uci.slice(2, 4),
                        }
                      : null
                  }
                  classification={currentReel.puzzle_mode || currentReel.analysis_source === 'material' ? null : currentMove?.classification ?? null}
                  isInteractive={isInteractive}
                  solutionMove={currentReel.puzzle_solution_moves?.[0]}
                  onSolved={handlePuzzleSolved}
                  onIncorrect={() => showToast('Try again. Find mate in one.')}
                />
              </div>

              {/* Right Sidebar */}
              <TikTokSidebar
                likesCount={currentReel.likes_count}
                commentsCount={currentReel.comments_count}
                bookmarksCount={currentReel.bookmarks_count}
                isLiked={currentReel.is_liked}
                isBookmarked={currentReel.is_bookmarked}
                authorAvatar={currentReel.author_avatar}
                authorName={currentReel.author_name}
                soundTitle={currentReel.sound_title}
                puzzleMode={currentReel.puzzle_mode}
                isInteractive={isInteractive}
                onToggleLike={handleToggleLike}
                onToggleBookmark={handleToggleBookmark}
                onOpenComments={() => setIsCommentsOpen(true)}
                onOpenAnalysis={() => setIsAnalysisOpen(true)}
                onFlipBoard={() => setIsFlipped(!isFlipped)}
                onToggleInteractive={() => setIsInteractive(!isInteractive)}
                onShare={handleShare}
              />
            </div>
          </div>
        )}

        {/* Bottom Information & Move Scrubber */}
        {currentReel && (
          <BottomInfo
            whitePlayer={currentReel.white_player}
            whiteElo={currentReel.white_elo}
            blackPlayer={currentReel.black_player}
            blackElo={currentReel.black_elo}
            result={currentReel.result}
            title={currentReel.title}
            subtitle={currentReel.subtitle}
            caption={currentReel.caption}
            hashtags={currentReel.hashtags}
            soundTitle={currentReel.sound_title}
            currentPly={currentPly}
            totalPlies={moves.length}
            currentMove={currentMove}
            isPlaying={isPlaying}
            speed={speed}
            onTogglePlay={() => setIsPlaying(!isPlaying)}
            onStepPrev={handleStepPrev}
            onStepNext={handleStepNext}
            onReset={() => {
              setIsPlaying(false);
              setCurrentPly(0);
              setToastMessage(null);
            }}
            onChangeSpeed={(s) => setSpeed(s)}
            onScrubPly={(ply) => {
              setCurrentPly(ply);
              if (moves[ply - 1]) playMoveSound(moves[ply - 1]);
            }}
          />
        )}

        {/* Up / Down Navigation Floater for Desktop */}
        <div className="hidden lg:flex absolute -right-16 top-1/2 -translate-y-1/2 flex-col gap-3">
          <button
            onClick={handlePrevReel}
            disabled={currentIndex === 0}
            className="p-3 bg-neutral-900 border border-white/10 rounded-full hover:bg-neutral-800 disabled:opacity-30 text-white transition-all shadow-xl"
            title="Previous Reel (Up Arrow)"
          >
            <ChevronUp className="w-5 h-5" />
          </button>
          <button
            onClick={handleNextReel}
            disabled={currentIndex >= feed.length - 1}
            className="p-3 bg-neutral-900 border border-white/10 rounded-full hover:bg-neutral-800 disabled:opacity-30 text-white transition-all shadow-xl"
            title="Next Reel (Down Arrow)"
          >
            <ChevronDown className="w-5 h-5" />
          </button>
        </div>
      </div>

      {/* Modals & Drawers */}
      {currentReel && (
        <>
          <CommentsDrawer
            isOpen={isCommentsOpen}
            onClose={() => setIsCommentsOpen(false)}
            comments={currentReel.comments}
            commentsCount={currentReel.comments_count}
            onAddComment={handleAddComment}
          />

          <AnalysisModal
            analysisSource={currentReel.analysis_source}
            isOpen={isAnalysisOpen}
            onClose={() => setIsAnalysisOpen(false)}
            whitePlayer={currentReel.white_player}
            blackPlayer={currentReel.black_player}
            result={currentReel.result}
            accuracy={currentReel.accuracy}
            keyMoments={currentReel.key_moments}
            moves={currentReel.moves}
            onSelectPly={(ply) => setCurrentPly(ply + 1)}
          />
        </>
      )}

      <ImportModal
        isOpen={isImportOpen}
        onClose={() => setIsImportOpen(false)}
        engineActive={engineActive}
        onImportFailed={() => setHealthRefresh((n) => n + 1)}
        onGameImported={() => {
          reload();
          showToast('Game analyzed and added to feed!');
        }}
      />
    </div>
  );
}
