import logging
import math
import threading
from typing import Any, Dict, Optional

import chess
import chess.engine

from app.core.config import config

logger = logging.getLogger("chesstok.analyzer")


def centipawns_to_win_chance(score_cp: Optional[int], mate_in: Optional[int]) -> float:
    """
    Converts Stockfish evaluation to win chance percentage (0% to 100%) from White's perspective.
    Uses the standard sigmoid model used by Lichess and Chess.com.
    """
    if mate_in is not None:
        if mate_in > 0:
            return 100.0
        elif mate_in < 0:
            return 0.0
        return 50.0

    if score_cp is None:
        return 50.0

    # Clamp cp to avoid math overflow
    clamped_cp = max(min(score_cp, 3000), -3000)
    # Lichess win chance formula
    win_rate = 50.0 + 50.0 * (2.0 / (1.0 + math.exp(-0.00368208 * clamped_cp)) - 1.0)
    return round(max(0.0, min(100.0, win_rate)), 1)


class EngineEvaluator:
    def __init__(self) -> None:
        self.engine_path = config.engine.engine_path
        self.default_depth = config.engine.depth
        self._lock = threading.Lock()
        self._engine: Optional[chess.engine.SimpleEngine] = None

    @property
    def is_available(self) -> bool:
        return self._engine is not None and not self._engine.returncode.done()

    def start(self) -> None:
        if self._engine is not None:
            return
        if not self.engine_path:
            logger.warning("Stockfish engine path not resolved. Using fallback heuristic evaluator.")
            return

        try:
            self._engine = chess.engine.SimpleEngine.popen_uci(self.engine_path)
            # configure options
            try:
                self._engine.configure({"Threads": config.engine.threads, "Hash": config.engine.hash_size_mb})
            except Exception as e:
                logger.warning(f"Could not configure engine options: {e}")
            logger.info(f"Initialized Stockfish engine successfully from {self.engine_path}")
        except Exception as e:
            logger.error(f"Failed to start Stockfish engine at {self.engine_path}: {e}")
            self._engine = None

    def close(self) -> None:
        if self._engine:
            try:
                self._engine.quit()
            except Exception:
                pass
            self._engine = None

    def evaluate_position(
        self,
        board: chess.Board,
        depth: Optional[int] = None,
        multipv: int = 1
    ) -> Dict[str, Any]:
        """
        Evaluates a chess.Board position.
        Returns:
            - score_cp: int (from White's perspective)
            - mate_in: Optional[int] (from White's perspective)
            - win_chance_white: float (0.0 to 100.0)
            - best_move_uci: str
            - best_move_san: str
            - top_lines: list of top moves with their scores
        """
        search_depth = depth or self.default_depth

        with self._lock:
            if not self._engine:
                raise RuntimeError("Stockfish unavailable. Restart the backend and try again.")
            try:
                limit = chess.engine.Limit(depth=search_depth)
                infos = self._engine.analyse(board, limit, multipv=multipv)
                if not infos or infos[0].get("score") is None:
                    raise RuntimeError("Missing engine score")

                top_lines = []
                best_move_uci = None
                best_move_san = None
                score_cp: Optional[int] = 0
                mate_in: Optional[int] = None

                for idx, info in enumerate(infos):
                    pv = info.get("pv", [])
                    move = pv[0] if pv else None
                    score = info.get("score")
                    
                    line_cp = None
                    line_mate = None

                    if score:
                        # Convert to White's perspective
                        score_white = score.white()
                        if score_white.is_mate():
                            line_mate = score_white.mate()
                        else:
                            line_cp = score_white.score()

                    if idx == 0:
                        score_cp = line_cp
                        mate_in = line_mate
                        if move:
                            best_move_uci = move.uci()
                            try:
                                best_move_san = board.san(move)
                            except Exception:
                                best_move_san = move.uci()

                    top_lines.append({
                        "pv_uci": [m.uci() for m in pv[:3]],
                        "score_cp": line_cp,
                        "mate_in": line_mate,
                        "best_move": move.uci() if move else None,
                    })

                # Both sides report mate 0 after checkmate. The side to move has lost.
                if board.is_checkmate():
                    win_chance = 0.0 if board.turn == chess.WHITE else 100.0
                else:
                    win_chance = centipawns_to_win_chance(score_cp, mate_in)

                return {
                    "score_cp": score_cp,
                    "mate_in": mate_in,
                    "win_chance_white": win_chance,
                    "best_move_uci": best_move_uci,
                    "best_move_san": best_move_san,
                    "top_lines": top_lines,
                }
            except Exception as e:
                logger.error(f"Engine evaluation error: {e}")
                self.close()
                raise RuntimeError("Stockfish analysis failed. Restart the backend and try again.") from e

    def material_evaluation(self, board: chess.Board) -> Dict[str, Any]:
        """Used only for built-in games when Stockfish is unavailable at startup."""
        if board.is_checkmate():
            return {
                "score_cp": None,
                "mate_in": 0,
                "win_chance_white": 0.0 if board.turn == chess.WHITE else 100.0,
                "best_move_uci": None,
                "best_move_san": None,
                "top_lines": [],
            }

        if board.is_stalemate() or board.is_insufficient_material():
            return {
                "score_cp": 0,
                "mate_in": None,
                "win_chance_white": 50.0,
                "best_move_uci": None,
                "best_move_san": None,
                "top_lines": [],
            }

        piece_values = {
            chess.PAWN: 100,
            chess.KNIGHT: 320,
            chess.BISHOP: 330,
            chess.ROOK: 500,
            chess.QUEEN: 900,
            chess.KING: 20000,
        }

        white_material = sum(len(board.pieces(pt, chess.WHITE)) * val for pt, val in piece_values.items())
        black_material = sum(len(board.pieces(pt, chess.BLACK)) * val for pt, val in piece_values.items())
        diff_cp = white_material - black_material

        win_chance = centipawns_to_win_chance(diff_cp, None)

        return {
            "score_cp": diff_cp,
            "mate_in": None,
            "win_chance_white": win_chance,
            "best_move_uci": None,
            "best_move_san": None,
            "top_lines": [],
        }


# Global singleton instance
evaluator = EngineEvaluator()
