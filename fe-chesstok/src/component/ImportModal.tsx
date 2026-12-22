import React, { useState, useEffect, useRef } from 'react';
import { X, UploadCloud, Loader2, Sparkles, ChevronRight, AlertTriangle } from 'lucide-react';
import { fetchImportJob, importChessCom, importLichess, startBackgroundImport } from '../services/api';
import { UserGameImport } from '../types';

interface ImportModalProps {
  isOpen: boolean;
  onClose: () => void;
  onGameImported: () => void;
  onImportFailed: () => void;
  engineActive?: boolean;
}

export const ImportModal: React.FC<ImportModalProps> = ({
  isOpen,
  onClose,
  onGameImported,
  onImportFailed,
  engineActive = true,
}) => {
  const [tab, setTab] = useState<'pgn' | 'chesscom' | 'lichess'>('pgn');
  const [pgnInput, setPgnInput] = useState('');
  const [username, setUsername] = useState('');
  const [importedGames, setImportedGames] = useState<UserGameImport[]>([]);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [progress, setProgress] = useState<{ pct: number; current: number; total: number } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const pollRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (pollRef.current !== null) {
        window.clearTimeout(pollRef.current);
      }
    };
  }, []);

  if (!isOpen) return null;

  const handleAnalyzePgn = async (pgn: string) => {
    if (!pgn.trim()) return;
    if (pgn.trim().length > 100_000) {
      setError('Import a single PGN of up to 100,000 characters.');
      return;
    }
    setError(null);
    setAnalyzing(true);
    setProgress({ pct: 0, current: 0, total: 0 });
    try {
      const job = await startBackgroundImport(pgn.trim(), 10);
      setProgress({ pct: job.progress, current: job.current_ply, total: job.total_plies });

      const poll = async (jobId: string): Promise<void> => {
        const status = await fetchImportJob(jobId);
        setProgress({
          pct: status.progress,
          current: status.current_ply,
          total: status.total_plies,
        });
        if (status.status === 'completed') {
          setAnalyzing(false);
          setProgress(null);
          onGameImported();
          onClose();
          return;
        }
        if (status.status === 'failed') {
          throw new Error(status.error || 'Background analysis failed');
        }
        await new Promise<void>((resolve) => {
          pollRef.current = window.setTimeout(resolve, 250);
        });
        return poll(jobId);
      };

      await poll(job.job_id);
    } catch (err: unknown) {
      onImportFailed();
      setError(err instanceof Error ? err.message : 'Analysis failed');
      setAnalyzing(false);
      setProgress(null);
    }
  };

  const handleFetchUserGames = async () => {
    if (!/^[a-zA-Z0-9_-]{1,50}$/.test(username.trim())) {
      setError('Enter a username with letters, numbers, underscores or hyphens.');
      return;
    }
    setError(null);
    setLoading(true);
    setImportedGames([]);
    try {
      const games =
        tab === 'chesscom'
          ? await importChessCom(username.trim())
          : await importLichess(username.trim());
      setImportedGames(games);
      if (games.length === 0) {
        setError(`No recent games found for ${username}`);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to fetch games');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md">
      <div className="w-full max-w-lg bg-neutral-900 border border-white/10 rounded-3xl shadow-2xl overflow-hidden max-h-[85vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-white/10 shrink-0 bg-neutral-950">
          <div className="flex items-center gap-2">
            <UploadCloud className="w-5 h-5 text-cyan-400" />
            <h3 className="text-base font-extrabold text-white">
              Import & Create ChessTok Reel
            </h3>
          </div>
          <button
            title="Close import"
            onClick={onClose}
            className="p-1 rounded-full hover:bg-white/10 text-neutral-400 hover:text-white"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Tabs */}
        <div className="flex border-b border-white/10 px-6 pt-3 gap-4 shrink-0 bg-neutral-950">
          <button
            onClick={() => {
              setTab('pgn');
              setError(null);
            }}
            className={`pb-3 text-xs font-bold transition-all border-b-2 ${
              tab === 'pgn'
                ? 'border-cyan-400 text-cyan-400'
                : 'border-transparent text-neutral-400 hover:text-white'
            }`}
          >
            Paste PGN
          </button>
          <button
            onClick={() => {
              setTab('chesscom');
              setError(null);
            }}
            className={`pb-3 text-xs font-bold transition-all border-b-2 ${
              tab === 'chesscom'
                ? 'border-cyan-400 text-cyan-400'
                : 'border-transparent text-neutral-400 hover:text-white'
            }`}
          >
            Chess.com Username
          </button>
          <button
            onClick={() => {
              setTab('lichess');
              setError(null);
            }}
            className={`pb-3 text-xs font-bold transition-all border-b-2 ${
              tab === 'lichess'
                ? 'border-cyan-400 text-cyan-400'
                : 'border-transparent text-neutral-400 hover:text-white'
            }`}
          >
            Lichess Username
          </button>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto space-y-4 flex-1 custom-scrollbar">
          {!engineActive && (
            <div className="p-3 bg-amber-500/15 border border-amber-500/30 rounded-xl text-amber-200 text-xs flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
              <span>Stockfish engine is unavailable. Importing and analyzing games is disabled.</span>
            </div>
          )}
          {error && (
            <div className="p-3 bg-rose-500/20 border border-rose-500/30 rounded-xl text-rose-300 text-xs">
              {error}
            </div>
          )}
          {analyzing && progress && (
            <div
              role="progressbar"
              aria-valuenow={progress.pct}
              aria-valuemin={0}
              aria-valuemax={100}
              className="p-3 bg-cyan-500/10 border border-cyan-500/30 rounded-xl space-y-2"
            >
              <div className="flex items-center justify-between text-xs text-cyan-300 font-semibold">
                <span>
                  Analyzing in background
                  {progress.total > 0 ? ` (${progress.current}/${progress.total} moves)` : '...'}
                </span>
                <span>{progress.pct}%</span>
              </div>
              <div className="w-full h-1.5 bg-neutral-800 rounded-full overflow-hidden">
                <div
                  className="h-full bg-cyan-400 transition-all duration-200"
                  style={{ width: `${progress.pct}%` }}
                />
              </div>
            </div>
          )}

          {tab === 'pgn' ? (
            <div className="space-y-4">
              <label className="block text-xs font-semibold text-neutral-300">
                Paste Portable Game Notation (PGN):
              </label>
              <textarea
                value={pgnInput}
                onChange={(e) => setPgnInput(e.target.value)}
                placeholder="[Event &quot;Live Chess&quot;]&#10;1. e4 e5 2. Nf3 Nc6..."
                rows={7}
                className="w-full bg-neutral-950 border border-white/10 rounded-xl p-3 text-xs font-mono text-white placeholder-neutral-600 focus:outline-none focus:border-cyan-400 resize-none"
              />
              <button
                onClick={() => handleAnalyzePgn(pgnInput)}
                disabled={!engineActive || analyzing || !pgnInput.trim()}
                className="w-full py-3 bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-black font-extrabold text-xs rounded-xl flex items-center justify-center gap-2 shadow-lg shadow-cyan-500/25 transition-all disabled:opacity-40"
              >
                {analyzing ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin text-black" />
                    <span>Stockfish is analyzing moves...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4 text-black" />
                    <span>Analyze & Create Reel</span>
                  </>
                )}
              </button>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex gap-2">
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder={`Enter ${tab === 'chesscom' ? 'Chess.com' : 'Lichess'} username...`}
                  className="flex-1 bg-neutral-950 border border-white/10 rounded-xl px-4 py-2.5 text-xs text-white placeholder-neutral-600 focus:outline-none focus:border-cyan-400"
                />
                <button
                  onClick={handleFetchUserGames}
                  disabled={loading || !username.trim()}
                  className="px-5 py-2.5 bg-neutral-800 hover:bg-neutral-700 text-white font-bold text-xs rounded-xl border border-white/10 transition-colors disabled:opacity-40"
                >
                  {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Search'}
                </button>
              </div>

              {/* Games list */}
              {importedGames.length > 0 && (
                <div className="space-y-2 mt-4">
                  <span className="text-[11px] font-bold uppercase text-neutral-400 tracking-wider">
                    Recent Games
                  </span>
                  {importedGames.map((g, idx) => (
                    <div
                      key={idx}
                      className="p-3 bg-neutral-950/70 border border-white/10 rounded-xl flex items-center justify-between hover:bg-neutral-800/80 transition-colors"
                    >
                      <div className="truncate max-w-[280px]">
                        <div className="text-xs font-bold text-white truncate">
                          {g.white} vs {g.black}
                        </div>
                        <div className="text-[10px] text-neutral-400 mt-0.5">
                          {g.time_control.toUpperCase()} • {g.result}
                        </div>
                      </div>
                      <button
                        onClick={() => handleAnalyzePgn(g.pgn)}
                        disabled={!engineActive || analyzing}
                        className="px-3 py-1.5 bg-cyan-500/20 hover:bg-cyan-500 text-cyan-300 hover:text-black font-extrabold text-[11px] rounded-lg transition-all flex items-center gap-1 border border-cyan-500/30 disabled:opacity-40"
                      >
                        {analyzing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : 'Analyze'}
                        <ChevronRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
