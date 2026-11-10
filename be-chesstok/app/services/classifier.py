import math
from typing import List, Tuple, Optional, Dict
import chess
from app.models.evaluation import (
    MoveClassification,
    MoveEvaluation,
    KeyMoment,
    GameAccuracy,
    PlayerAccuracyCounts,
    GameAnalysis,
)
from app.services.parser import ParsedGame, ParsedMove
from app.services.analyzer import evaluator, centipawns_to_win_chance


PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}


def check_is_sacrifice(board_before: chess.Board, move: chess.Move, board_after: chess.Board) -> bool:
    """Detects whether a move is a genuine tactical piece sacrifice."""
    moving_piece = board_before.piece_at(move.from_square)
    if not moving_piece or moving_piece.piece_type == chess.PAWN or moving_piece.piece_type == chess.KING:
        return False

    moving_val = PIECE_VALUES.get(moving_piece.piece_type, 0)
    dest_piece = board_before.piece_at(move.to_square)
    captured_val = PIECE_VALUES.get(dest_piece.piece_type, 0) if dest_piece else 0

    # If moved into square attacked by enemy and not defended or lower piece attacks it
    # or sacrificed without immediate equal capture
    if captured_val < moving_val:
        enemy_color = not board_before.turn
        attackers = board_after.attackers(enemy_color, move.to_square)
        if attackers:
            return True

    return False


def classify_move(
    board_before: chess.Board,
    move: chess.Move,
    eval_before: Dict,
    eval_after: Dict,
    ply: int,
) -> Tuple[MoveClassification, bool, str]:
    """
    Classifies a move and returns (classification, is_sacrifice, commentary).
    """
    is_white = board_before.turn == chess.WHITE
    board_after = board_before.copy()
    board_after.push(move)

    # Win chance from perspective of player who made the move
    win_before = eval_before["win_chance_white"] if is_white else (100.0 - eval_before["win_chance_white"])
    win_after = eval_after["win_chance_white"] if is_white else (100.0 - eval_after["win_chance_white"])
    
    # Win chance loss (positive = bad for moving player)
    win_loss = max(0.0, win_before - win_after)

    # Centipawn loss
    cp_before = eval_before["score_cp"]
    cp_after = eval_after["score_cp"]

    # Detect sacrifice
    is_sac = check_is_sacrifice(board_before, move, board_after)
    san = board_before.san(move)
    is_best_engine_move = eval_before["best_move_uci"] == move.uci()

    # Opening book moves (first 3-4 full moves if reasonable eval)
    if ply < 6 and win_loss < 4.0:
        return MoveClassification.BOOK, False, f"Standard theoretical opening move ({san})."

    # Check for BRILLIANT (!!)
    # Sacrifice where moving player remains clearly ahead and it was a top move
    if is_sac and is_best_engine_move and win_after >= 55.0 and win_loss <= 2.0:
        commentary = f"BRILLIANT sacrifice! {san} blows open the defenses with lethal precision."
        return MoveClassification.BRILLIANT, True, commentary

    # Check for checkmate deliver
    if board_after.is_checkmate():
        return MoveClassification.BEST, is_sac, f"Checkmate! A decisive finish with {san}."

    # GREAT (!)
    if is_best_engine_move and win_loss <= 1.0 and win_before < 60.0 and win_after > 70.0:
        return MoveClassification.GREAT, is_sac, f"A great find! {san} critically shifts the advantage."

    # BEST (⭐)
    if is_best_engine_move or win_loss <= 1.5:
        return MoveClassification.BEST, is_sac, f"The best move on the board."

    # EXCELLENT (✓)
    if win_loss <= 4.0:
        return MoveClassification.EXCELLENT, is_sac, f"An excellent move maintaining solid pressure."

    # GOOD
    if win_loss <= 8.0:
        return MoveClassification.GOOD, is_sac, f"A good natural move."

    # MISS (✕) - Missed a big advantage/tactic that was available
    if win_before >= 75.0 and win_after < 60.0 and eval_before.get("best_move_san"):
        return MoveClassification.MISS, False, f"Missed a winning opportunity! Best was {eval_before['best_move_san']}."

    # INACCURACY (?!)
    if win_loss <= 15.0:
        best_hint = f" Best was {eval_before['best_move_san']}." if eval_before.get("best_move_san") else ""
        return MoveClassification.INACCURACY, False, f"An inaccuracy that gives away some ground.{best_hint}"

    # MISTAKE (?)
    if win_loss <= 25.0:
        best_hint = f" Best was {eval_before['best_move_san']}." if eval_before.get("best_move_san") else ""
        return MoveClassification.MISTAKE, False, f"Mistake! {san} allows the opponent back into the game.{best_hint}"

    # BLUNDER (??)
    best_hint = f" Best was {eval_before['best_move_san']}." if eval_before.get("best_move_san") else ""
    return MoveClassification.BLUNDER, False, f"BLUNDER! {san} dramatically swings the evaluation.{best_hint}"


def calculate_accuracy(win_losses: List[float]) -> float:
    """Calculates Chess.com-style accuracy percentage based on win chance losses."""
    if not win_losses:
        return 85.0
    scores = []
    for loss in win_losses:
        # Smooth exponential drop: 0 loss = 100%, 5% loss = ~90%, 20% loss = ~50%
        score = 100.0 * math.exp(-0.04 * loss)
        scores.append(score)
    avg_score = sum(scores) / len(scores)
    return round(max(10.0, min(99.9, avg_score)), 1)


def generate_viral_caption(white: str, black: str, key_moments: List[KeyMoment], result: str) -> Tuple[str, str, List[str]]:
    """Generates viral TikTok titles, captions, and hashtags."""
    has_brilliant = any(km.classification == MoveClassification.BRILLIANT for km in key_moments)
    has_blunder = any(km.classification == MoveClassification.BLUNDER for km in key_moments)

    hashtags = ["#chesstok", "#chess", "#chessgame", "#grandmaster"]

    if has_brilliant:
        title = f"The INSANE Sacrifice that broke the board! 🔥"
        subtitle = f"{white} vs {black} Masterpiece"
        caption = f"Watch how this brilliant move completely shatters the game! Stockfish didn't see it coming until it was too late! 🤯♟️"
        hashtags.extend(["#brilliant", "#queensacrifice", "#chessmaster"])
    elif has_blunder:
        title = f"The Most Painful Chess Blunder Ever Seen 💀"
        subtitle = f"{white} vs {black}"
        caption = f"From completely winning to losing in one move! You won't believe what happened here... 😭"
        hashtags.extend(["#blunder", "#chesstactics", "#oops"])
    else:
        title = f"Masterclass Chess: {white} vs {black} ⚡"
        subtitle = f"Clash of Titans ({result})"
        caption = f"Pure tactical precision! Every single move counted in this intense duel. Would you have found these moves? ♟️"
        hashtags.extend(["#chessmoves", "#tactics", "#checkmate"])

    return title, subtitle, hashtags


def analyze_game(parsed_game: ParsedGame, depth: int = 12) -> GameAnalysis:
    """
    Performs full move-by-move engine evaluation and classification for a game.
    """
    board = chess.Board(parsed_game.starting_fen)
    moves_evaluations: List[MoveEvaluation] = []
    key_moments: List[KeyMoment] = []

    white_counts = PlayerAccuracyCounts()
    black_counts = PlayerAccuracyCounts()
    white_losses: List[float] = []
    black_losses: List[float] = []

    # Initial evaluation
    current_eval = evaluator.evaluate_position(board, depth=depth)

    for parsed_move in parsed_game.moves:
        move = chess.Move.from_uci(parsed_move.uci)
        is_white = board.turn == chess.WHITE
        color_str = "white" if is_white else "black"

        board_before = board.copy()
        board.push(move)
        fen_after = board.fen()

        # Evaluate after move
        next_eval = evaluator.evaluate_position(board, depth=depth)

        # Classify
        classification, is_sac, commentary = classify_move(
            board_before=board_before,
            move=move,
            eval_before=current_eval,
            eval_after=next_eval,
            ply=parsed_move.ply,
        )

        # Track win loss for accuracy
        win_before = current_eval["win_chance_white"] if is_white else (100.0 - current_eval["win_chance_white"])
        win_after = next_eval["win_chance_white"] if is_white else (100.0 - next_eval["win_chance_white"])
        loss = max(0.0, win_before - win_after)

        counts = white_counts if is_white else black_counts
        if is_white:
            white_losses.append(loss)
        else:
            black_losses.append(loss)

        if classification == MoveClassification.BRILLIANT:
            counts.brilliant += 1
        elif classification == MoveClassification.GREAT:
            counts.great += 1
        elif classification == MoveClassification.BEST or classification == MoveClassification.BOOK:
            counts.best += 1
        elif classification == MoveClassification.EXCELLENT:
            counts.excellent += 1
        elif classification == MoveClassification.GOOD:
            counts.good += 1
        elif classification == MoveClassification.INACCURACY:
            counts.inaccuracy += 1
        elif classification == MoveClassification.MISTAKE:
            counts.mistake += 1
        elif classification == MoveClassification.BLUNDER:
            counts.blunder += 1
        elif classification == MoveClassification.MISS:
            counts.miss += 1

        move_eval = MoveEvaluation(
            ply=parsed_move.ply,
            move_number=parsed_move.move_number,
            color=color_str,
            san=parsed_move.san,
            uci=parsed_move.uci,
            fen_before=parsed_move.fen_before,
            fen_after=fen_after,
            score_cp=next_eval["score_cp"],
            mate_in=next_eval["mate_in"],
            win_chance_white=next_eval["win_chance_white"],
            best_move_san=current_eval.get("best_move_san"),
            best_move_uci=current_eval.get("best_move_uci"),
            classification=classification,
            is_sacrifice=is_sac,
            commentary=commentary,
        )
        moves_evaluations.append(move_eval)

        # Add key moments (brilliant, blunder, decisive moves, mate)
        if classification in (MoveClassification.BRILLIANT, MoveClassification.BLUNDER, MoveClassification.GREAT) or board.is_checkmate():
            km_title = f"{classification.value.upper()} by {color_str.capitalize()}: {parsed_move.san}"
            key_moments.append(
                KeyMoment(
                    ply=parsed_move.ply,
                    move_number=parsed_move.move_number,
                    color=color_str,
                    san=parsed_move.san,
                    classification=classification,
                    title=km_title,
                    description=commentary or "",
                    fen_before=parsed_move.fen_before,
                    fen_after=fen_after,
                )
            )

        current_eval = next_eval

    white_acc = calculate_accuracy(white_losses)
    black_acc = calculate_accuracy(black_losses)

    game_id = f"game_{abs(hash(parsed_game.white + parsed_game.black + str(len(parsed_game.moves))))}"

    return GameAnalysis(
        id=game_id,
        event=parsed_game.event,
        site=parsed_game.site,
        date=parsed_game.date,
        white=parsed_game.white,
        black=parsed_game.black,
        white_elo=parsed_game.white_elo,
        black_elo=parsed_game.black_elo,
        result=parsed_game.result,
        opening=parsed_game.opening,
        accuracy=GameAccuracy(
            white=white_acc,
            black=black_acc,
            white_counts=white_counts,
            black_counts=black_counts,
        ),
        moves=moves_evaluations,
        key_moments=key_moments,
        pgn=" ".join(m.san for m in moves_evaluations),
    )
