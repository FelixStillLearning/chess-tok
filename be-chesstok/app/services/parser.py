import io
from typing import Dict, List, Optional

import chess
import chess.pgn


class ParsedMove:
    def __init__(
        self,
        ply: int,
        move_number: int,
        color: str,
        san: str,
        uci: str,
        fen_before: str,
        fen_after: str,
        is_capture: bool,
        is_check: bool,
        is_castling: bool,
        is_promotion: bool,
        captured_piece: Optional[str] = None,
        promoted_piece: Optional[str] = None,
    ):
        self.ply = ply
        self.move_number = move_number
        self.color = color
        self.san = san
        self.uci = uci
        self.fen_before = fen_before
        self.fen_after = fen_after
        self.is_capture = is_capture
        self.is_check = is_check
        self.is_castling = is_castling
        self.is_promotion = is_promotion
        self.captured_piece = captured_piece
        self.promoted_piece = promoted_piece


class ParsedGame:
    def __init__(
        self,
        headers: Dict[str, str],
        moves: List[ParsedMove],
        starting_fen: str,
        result: str,
        white: str,
        black: str,
        white_elo: Optional[str] = None,
        black_elo: Optional[str] = None,
        event: Optional[str] = None,
        site: Optional[str] = None,
        date: Optional[str] = None,
        eco: Optional[str] = None,
        opening: Optional[str] = None,
    ):
        self.headers = headers
        self.moves = moves
        self.starting_fen = starting_fen
        self.result = result
        self.white = white
        self.black = black
        self.white_elo = white_elo
        self.black_elo = black_elo
        self.event = event
        self.site = site
        self.date = date
        self.eco = eco
        self.opening = opening


def parse_pgn_text(pgn_text: str) -> ParsedGame:
    """Parses a PGN string into a structured ParsedGame object with full move trajectory."""
    pgn_io = io.StringIO(pgn_text.strip())
    game = chess.pgn.read_game(pgn_io)
    if game is None:
        raise ValueError("Invalid PGN text: could not parse chess game.")

    if game.errors:
        raise ValueError(f"Invalid game: {game.errors[0]}")
    if pgn_io.read().strip():
        raise ValueError("Import one game at a time.")

    headers = dict(game.headers)
    white = headers.get("White", "White Player")
    black = headers.get("Black", "Black Player")
    white_elo = headers.get("WhiteElo")
    black_elo = headers.get("BlackElo")
    result = headers.get("Result", "*")
    event = headers.get("Event", "Casual Game")
    site = headers.get("Site", "ChessTok")
    date = headers.get("Date", "????.??.??")
    eco = headers.get("ECO")
    opening = headers.get("Opening", eco)

    board = game.board()
    if type(board) is not chess.Board or board.chess960 or not board.is_valid():
        raise ValueError("A valid standard chess position is required.")
    starting_fen = board.fen()
    moves: List[ParsedMove] = []

    ply = 0
    node: chess.pgn.GameNode = game
    while node.variations:
        next_node = node.variation(0)
        move = next_node.move
        if not move or not board.is_legal(move):
            raise ValueError(f"Illegal move at ply {ply + 1}.")
        if ply >= 600:
            raise ValueError("Import at most 600 plies per game.")
        color = "white" if board.turn == chess.WHITE else "black"
        move_number = board.fullmove_number
        san = board.san(move)
        uci = move.uci()
        fen_before = board.fen()

        is_capture = board.is_capture(move)
        is_castling = board.is_castling(move)
        is_promotion = move.promotion is not None
        captured_piece = None
        if is_capture:
            cap_sq = move.to_square
            if board.is_en_passant(move):
                captured_piece = "p"
            else:
                p = board.piece_at(cap_sq)
                captured_piece = p.symbol() if p else None

        promoted_piece = chess.piece_symbol(move.promotion) if move.promotion else None

        board.push(move)
        fen_after = board.fen()
        is_check = board.is_check()

        parsed_move = ParsedMove(
            ply=ply,
            move_number=move_number,
            color=color,
            san=san,
            uci=uci,
            fen_before=fen_before,
            fen_after=fen_after,
            is_capture=is_capture,
            is_check=is_check,
            is_castling=is_castling,
            is_promotion=is_promotion,
            captured_piece=captured_piece,
            promoted_piece=promoted_piece,
        )
        moves.append(parsed_move)
        node = next_node
        ply += 1

    return ParsedGame(
        headers=headers,
        moves=moves,
        starting_fen=starting_fen,
        result=result,
        white=white,
        black=black,
        white_elo=white_elo,
        black_elo=black_elo,
        event=event,
        site=site,
        date=date,
        eco=eco,
        opening=opening,
    )
