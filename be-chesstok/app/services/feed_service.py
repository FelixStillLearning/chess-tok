import uuid
from typing import List, Optional, Dict
from app.models.evaluation import (
    FeedReel,
    MoveEvaluation,
    MoveClassification,
    KeyMoment,
    Comment,
    GameAccuracy,
    PlayerAccuracyCounts,
)
from app.services.parser import parse_pgn_text
from app.services.classifier import analyze_game, generate_viral_caption


# Initial curated viral reels for the ChessTok feed
PRELOADED_PGNS = [
    {
        "id": "reel_opera_game",
        "title": "Paul Morphy's Immortal Opera Game 🎭👑",
        "subtitle": "Paul Morphy vs Duke & Count (Paris, 1858)",
        "caption": "The most famous chess game in history! Watch Morphy sacrifice EVERYTHING to deliver checkmate while listening to The Barber of Seville at the Paris Opera! 🎼♟️ #chesstok #immortal #paulmorphy",
        "hashtags": ["#chesstok", "#paulmorphy", "#operagame", "#brilliant", "#queensacrifice"],
        "category": "immortal",
        "sound_title": "Opera House Classics - Dramatic Orchestra Remix",
        "author_name": "Grandmaster Vault",
        "author_avatar": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=100&h=100&fit=crop&crop=faces",
        "likes_count": 48200,
        "comments_count": 834,
        "bookmarks_count": 12400,
        "pgn": """[Event "Paris Opera"]
[Site "Paris FRA"]
[Date "1858.10.21"]
[Round "?"]
[White "Paul Morphy"]
[Black "Duke Karl / Count Isouard"]
[Result "1-0"]

1. e4 e5 2. Nf3 d6 3. d4 Bg4 4. dxe5 Bxf3 5. Qxf3 dxe5 6. Bc4 Nf6 7. Qb3 Qe7 8. Nc3 c6 9. Bg5 b5 10. Nxb5 cxb5 11. Bxb5+ Nbd7 12. O-O-O Rd8 13. Rxd7 Rxd7 14. Rd1 Qe6 15. Bxd7+ Nxd7 16. Qb8+ Nxb8 17. Rd8# 1-0""",
        "comments": [
            Comment(id="c1", author="chess_nerd_99", avatar="https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=60&h=60&fit=crop", text="Qb8+ is pure poetry. Sacrificing the queen just to mate with Rook and Bishop!", likes=421, time_ago="2h ago"),
            Comment(id="c2", author="magnus_fan", avatar="https://images.unsplash.com/photo-1570295999919-56ceb5ecca61?w=60&h=60&fit=crop", text="Morphy was playing in the year 2026 back in 1858 🐐", likes=189, time_ago="4h ago"),
            Comment(id="c3", author="tactics_queen", avatar="https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=60&h=60&fit=crop", text="Imagine sitting in an opera box getting roasted in 17 moves lmao", likes=95, time_ago="6h ago"),
        ]
    },
    {
        "id": "reel_fischer_century",
        "title": "13-Year-Old Fischer's Game of the Century! 🤯",
        "subtitle": "Donald Byrne vs Bobby Fischer (New York, 1956)",
        "caption": "Bobby Fischer was ONLY 13 when he uncorked 17... Be6!!, leaving his Queen completely unguarded. Byrne took the Queen and walked straight into a windmill execution! 🔥♟️",
        "hashtags": ["#chesstok", "#bobbyfischer", "#gameofthecentury", "#brilliant", "#tactics"],
        "category": "immortal",
        "sound_title": "Fischer's Pulse - Intense Viral Trap Beat",
        "author_name": "Chess Archives",
        "author_avatar": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=100&h=100&fit=crop&crop=faces",
        "likes_count": 89400,
        "comments_count": 1420,
        "bookmarks_count": 28300,
        "pgn": """[Event "Rosenwald Memorial"]
[Site "New York, NY USA"]
[Date "1956.10.17"]
[Round "8"]
[White "Donald Byrne"]
[Black "Robert James Fischer"]
[Result "0-1"]

1. Nf3 Nf6 2. c4 g6 3. Nc3 Bg7 4. d4 O-O 5. Bf4 d5 6. Qb3 dxc4 7. Qxc4 c6 8. e4 Nbd7 9. Rd1 Nb6 10. Qc5 Bg4 11. Bg5 Na4 12. Qa3 Nxc3 13. bxc3 Nxe4 14. Bxe7 Qb6 15. Bc4 Nxc3 16. Bc5 Rfe8+ 17. Kf1 Be6 18. Bxb6 Bxc4+ 19. Kg1 Ne2+ 20. Kf1 Nxd4+ 21. Kg1 Ne2+ 22. Kf1 Nc3+ 23. Kg1 axb6 24. Qb4 Ra4 25. Qxb6 Nxd1 26. h3 Rxa2 27. Kh2 Nxf2 28. Re1 Rxe1 29. Qd8+ Bf8 30. Nxe1 Bd5 31. Nf3 Ne4 32. Qb8 b5 33. h4 h5 34. Ne5 Kg7 35. Kg1 Bc5+ 36. Kf1 Ng3+ 37. Ke1 Bb4+ 38. Kd1 Bb3+ 39. Kc1 Ne2+ 40. Kb1 Nc3+ 41. Kc1 Rc2# 0-1""",
        "comments": [
            Comment(id="c4", author="fischer_legacy", avatar="https://images.unsplash.com/photo-1522075469751-3a6694fb2f61?w=60&h=60&fit=crop", text="17... Be6 is regarded by many GMs as the greatest move in chess history.", likes=582, time_ago="1d ago"),
            Comment(id="c5", author="noob_to_master", avatar="https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=60&h=60&fit=crop", text="Bro gave up the queen and proceeded to check him 9 times in a row with double discover attacks 😂", likes=310, time_ago="1d ago")
        ]
    },
    {
        "id": "reel_kasparov_immortal",
        "title": "Garry Kasparov's IMMORTAL Rook Sacrifice 👑🔥",
        "subtitle": "Garry Kasparov vs Veselin Topalov (Wijk aan Zee, 1999)",
        "caption": "Widely voted the greatest chess game ever played! Kasparov sacrifices BOTH rooks to drag Topalov's King all the way to the other side of the board! Unbelievable tactical vision! 🤯♟️",
        "hashtags": ["#chesstok", "#kasparov", "#immortal", "#brilliant", "#tactics"],
        "category": "immortal",
        "sound_title": "Epic Boss Battle Orchestral - Kasparov Theme",
        "author_name": "Chess Archives",
        "author_avatar": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=100&h=100&fit=crop&crop=faces",
        "likes_count": 94200,
        "comments_count": 1820,
        "bookmarks_count": 31400,
        "pgn": """[Event "Hoogovens"]
[Site "Wijk aan Zee NED"]
[Date "1999.01.20"]
[Round "4"]
[White "Garry Kasparov"]
[Black "Veselin Topalov"]
[Result "1-0"]

1. e4 d6 2. d4 Nf6 3. Nc3 g6 4. Be3 Bg7 5. Qd2 c6 6. f3 b5 7. Nge2 Nbd7 8. Bh6 Bxh6 9. Qxh6 Bb7 10. a3 e5 11. O-O-O Qe7 12. Kb1 a6 13. Nc1 O-O-O 14. Nb3 exd4 15. Rxd4 c5 16. Rd1 Nb6 17. g3 Kb8 18. Na5 Ba8 19. Bh3 d5 20. Qf4+ Ka7 21. Rhe1 d4 22. Nd5 Nbxd5 23. exd5 Qd6 24. Rxd4 cxd4 25. Re7+ Kb6 26. Qxd4+ Kxa5 27. b4+ Ka4 28. Qc3 Qxd5 29. Ra7 Bb7 30. Rxb7 Qc4 31. Qxf6 Kxa3 32. Qxa6+ Kxb4 33. c3+ Kxc3 34. Qa1+ Kd2 35. Qb2+ Kd1 36. Bf1 Rd2 37. Rd7 Rxd7 38. Bxc4 bxc4 39. Qxh8 Rd3 40. Qa8 c3 41. Qa4+ Ke1 42. f4 f5 43. Kc1 Rd2 44. Qa7 1-0""",
        "comments": [
            Comment(id="c6", author="topalov_respect", avatar="https://images.unsplash.com/photo-1492562080023-ab3db95bfbce?w=60&h=60&fit=crop", text="24. Rxd4!! is the cleanest, deepest tactical rook sacrifice in history.", likes=612, time_ago="2d ago"),
            Comment(id="c7", author="king_hunter", avatar="https://images.unsplash.com/photo-1522075469751-3a6694fb2f61?w=60&h=60&fit=crop", text="Walking the king to a4 in a grandmaster game is wild 😭", likes=340, time_ago="1d ago")
        ]
    },
    {
        "id": "reel_puzzle_smothered",
        "title": "GUESS THE MOVE: The Legendary Smothered Mate! ⚡",
        "subtitle": "Interactive Tactical Challenge",
        "caption": "Can you spot the winning move before the timer runs out? Hint: The king is completely boxed in by his own army! Tap 'Solve' to try your move! 🧠♟️",
        "hashtags": ["#guessthemove", "#smotheredmate", "#chesstactics", "#chesstok", "#puzzle"],
        "category": "tactics",
        "sound_title": "Thinking Music - Lo-Fi Chill Beats",
        "author_name": "Tactics Trainer",
        "author_avatar": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=100&h=100&fit=crop&crop=faces",
        "likes_count": 62300,
        "comments_count": 912,
        "bookmarks_count": 18900,
        "puzzle_mode": True,
        "puzzle_fen": "6k1/5ppp/8/8/8/8/4QPPP/5NK1 w - - 0 1",
        "puzzle_solution_moves": ["e2e8"],
        "puzzle_hint": "Look for a direct back-rank strike!",
        "pgn": """[Event "Smothered Mate Demo"]
[Site "ChessTok"]
[Date "2026.11.10"]
[White "Tactics Master"]
[Black "Opponent"]
[Result "1-0"]

1. e4 c5 2. Nf3 Nc6 3. d4 cxd4 4. Nxd4 e5 5. Nb5 d6 6. N1c3 a6 7. Na3 b5 8. Nd5 Nge7 9. c4 Nxd5 10. cxd5 Nd4 11. Be3 Qa5+ 12. Bd2 Qb6 13. Bd3 Be7 14. O-O O-O 15. Nc2 f5 16. Nxd4 Qxd4 17. Bc3 Qb6 18. exf5 Bxf5 19. Bxf5 Rxf5 20. Qg4 Raf8 21. Rae1 Rxf2 22. Qe6+ Kh8 23. Rxf2 Qxf2+ 24. Kh1 Qf1+ 25. Rxf1 Rxf1# 0-1""",
        "comments": [
            Comment(id="c7", author="puzzle_solver", avatar="https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=60&h=60&fit=crop", text="Found it in 2 seconds! Classic back rank deflection 🔥", likes=210, time_ago="3h ago")
        ]
    }
]


class FeedService:
    def __init__(self):
        self._reels: Dict[str, FeedReel] = {}
        self._init_reels()

    def _init_reels(self):
        for item in PRELOADED_PGNS:
            try:
                parsed = parse_pgn_text(item["pgn"])
                analysis = analyze_game(parsed, depth=10)

                reel = FeedReel(
                    id=item["id"],
                    title=item["title"],
                    subtitle=item["subtitle"],
                    caption=item["caption"],
                    hashtags=item["hashtags"],
                    category=item.get("category", "viral"),
                    sound_title=item.get("sound_title", "ChessTok Original Sound"),
                    author_name=item.get("author_name", "ChessTok Official"),
                    author_avatar=item.get("author_avatar", "https://images.unsplash.com/photo-1529699211952-734e80c4d42b?w=100&h=100&fit=crop&crop=faces"),
                    white_player=parsed.white,
                    white_elo=parsed.white_elo,
                    black_player=parsed.black,
                    black_elo=parsed.black_elo,
                    result=parsed.result,
                    likes_count=item.get("likes_count", 1500),
                    comments_count=item.get("comments_count", 25),
                    bookmarks_count=item.get("bookmarks_count", 320),
                    moves=analysis.moves,
                    key_moments=analysis.key_moments,
                    accuracy=analysis.accuracy,
                    puzzle_mode=item.get("puzzle_mode", False),
                    puzzle_fen=item.get("puzzle_fen"),
                    puzzle_solution_moves=item.get("puzzle_solution_moves"),
                    puzzle_hint=item.get("puzzle_hint"),
                    comments=item.get("comments", []),
                )
                self._reels[reel.id] = reel
            except Exception as e:
                print(f"Error initializing preloaded reel {item['id']}: {e}")

    def get_feed(self, category: Optional[str] = None) -> List[FeedReel]:
        reels = list(self._reels.values())
        if category and category != "all":
            filtered = [r for r in reels if r.category == category]
            return filtered if filtered else reels
        return reels

    def get_reel(self, reel_id: str) -> Optional[FeedReel]:
        return self._reels.get(reel_id)

    def toggle_like(self, reel_id: str) -> Optional[FeedReel]:
        reel = self._reels.get(reel_id)
        if not reel:
            return None
        reel.is_liked = not reel.is_liked
        reel.likes_count += 1 if reel.is_liked else -1
        return reel

    def toggle_bookmark(self, reel_id: str) -> Optional[FeedReel]:
        reel = self._reels.get(reel_id)
        if not reel:
            return None
        reel.is_bookmarked = not reel.is_bookmarked
        reel.bookmarks_count += 1 if reel.is_bookmarked else -1
        return reel

    def add_comment(self, reel_id: str, author: str, text: str) -> Optional[Comment]:
        reel = self._reels.get(reel_id)
        if not reel:
            return None
        new_comment = Comment(
            id=str(uuid.uuid4())[:8],
            author=author,
            avatar=f"https://api.dicebear.com/7.x/bottts/svg?seed={author}",
            text=text,
            likes=0,
            time_ago="Just now",
        )
        reel.comments.insert(0, new_comment)
        reel.comments_count += 1
        return new_comment

    def add_custom_game_reel(self, analysis: GameAnalysis) -> FeedReel:
        """Creates a viral ChessTok reel from a newly analyzed game."""
        title, subtitle, hashtags = generate_viral_caption(
            analysis.white, analysis.black, analysis.key_moments, analysis.result
        )

        new_reel = FeedReel(
            id=f"user_{analysis.id}",
            title=title,
            subtitle=subtitle,
            caption=f"Game review between {analysis.white} and {analysis.black}! Accuracy: White {analysis.accuracy.white}%, Black {analysis.accuracy.black}%. #chesstok #analysis",
            hashtags=hashtags,
            category="community",
            sound_title="ChessTok Community Review - Trending Audio",
            author_name="ChessTok User",
            author_avatar="https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=100&h=100&fit=crop&crop=faces",
            white_player=analysis.white,
            white_elo=analysis.white_elo,
            black_player=analysis.black,
            black_elo=analysis.black_elo,
            result=analysis.result,
            likes_count=1,
            comments_count=0,
            bookmarks_count=0,
            moves=analysis.moves,
            key_moments=analysis.key_moments,
            accuracy=analysis.accuracy,
            comments=[],
        )
        # Prepend to feed so it shows up at the top
        self._reels[new_reel.id] = new_reel
        return new_reel


feed_service = FeedService()
