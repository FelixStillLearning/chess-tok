from typing import Annotated, List

import httpx
from fastapi import APIRouter, HTTPException, Path

from app.models.reports import ImportJobResponse, PGNAnalysisRequest, UserGameImport
from app.services.analyzer import evaluator
from app.services.import_jobs import import_job_manager
from app.services.parser import parse_pgn_text

Username = Annotated[str, Path(pattern=r"^[a-zA-Z0-9_-]{1,50}$")]

router = APIRouter(prefix="/api/import", tags=["import"])


@router.post("/analyze", response_model=ImportJobResponse, status_code=202)
def start_import_analysis(payload: PGNAnalysisRequest) -> ImportJobResponse:
    """Starts background Stockfish analysis for an imported PGN and creates up to 3 reels."""
    if not evaluator.is_available:
        raise HTTPException(
            status_code=503,
            detail="Stockfish engine is not available. Import and analysis require Stockfish.",
        )

    try:
        parsed = parse_pgn_text(payload.pgn)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse PGN: {str(e)}") from e

    if not parsed.moves:
        raise HTTPException(status_code=400, detail="PGN has no valid moves.")

    job = import_job_manager.start_job(parsed, depth=payload.depth or 10)
    return ImportJobResponse(
        job_id=job.job_id,
        status=job.status,
        progress=job.progress,
        current_ply=job.current_ply,
        total_plies=job.total_plies,
        reel_ids=job.reel_ids,
        error=job.error,
    )


@router.get("/jobs/{job_id}", response_model=ImportJobResponse)
def get_import_job_status(job_id: str) -> ImportJobResponse:
    job = import_job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Import job not found")
    return ImportJobResponse(
        job_id=job.job_id,
        status=job.status,
        progress=job.progress,
        current_ply=job.current_ply,
        total_plies=job.total_plies,
        reel_ids=job.reel_ids,
        error=job.error,
    )


@router.get("/chesscom/{username}", response_model=List[UserGameImport])
async def import_chesscom_games(username: Username) -> List[UserGameImport]:
    """Fetches the latest games of a Chess.com user."""
    headers = {"User-Agent": "ChessTok/1.0 (chesstok@personal.dev)"}
    async with httpx.AsyncClient(timeout=10.0, headers=headers) as client:
        # Step 1: get monthly archives
        archives_url = f"https://api.chess.com/pub/player/{username.lower()}/games/archives"
        try:
            resp = await client.get(archives_url)
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail=f"Chess.com user '{username}' not found.")
            resp.raise_for_status()
            archives_data = resp.json()
            archives = archives_data.get("archives", [])
            if not archives:
                return []
        except HTTPException:
            raise
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=resp.status_code, detail=f"Chess.com API error: {str(e)}") from e
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to fetch Chess.com archives: {str(e)}") from e

        # Step 2: fetch latest month archive
        latest_archive_url = archives[-1]
        if not isinstance(latest_archive_url, str) or not latest_archive_url.startswith("https://api.chess.com/pub/player/"):
            raise HTTPException(status_code=502, detail="Invalid Chess.com archive URL.")
        try:
            games_resp = await client.get(latest_archive_url)
            games_resp.raise_for_status()
            games_data = games_resp.json()
            raw_games = games_data.get("games", [])
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to fetch games list: {str(e)}") from e

        # Parse and return last 10 games
        results: List[UserGameImport] = []
        for g in reversed(raw_games[-10:]):
            pgn = g.get("pgn", "")
            if not pgn:
                continue
            white_info = g.get("white", {})
            black_info = g.get("black", {})
            results.append(
                UserGameImport(
                    url=g.get("url", ""),
                    pgn=pgn,
                    white=f"{white_info.get('username', 'White')} ({white_info.get('rating', '?')})",
                    black=f"{black_info.get('username', 'Black')} ({black_info.get('rating', '?')})",
                    result=f"{white_info.get('result', '')} - {black_info.get('result', '')}",
                    time_control=g.get("time_class", "blitz"),
                    date=str(g.get("end_time", "")),
                )
            )

        return results


@router.get("/lichess/{username}", response_model=List[UserGameImport])
async def import_lichess_games(username: Username) -> List[UserGameImport]:
    """Fetches the latest games of a Lichess user."""
    url = f"https://lichess.org/api/games/user/{username}?max=10&pgnInJson=true"
    headers = {"Accept": "application/x-ndjson", "User-Agent": "ChessTok/1.0"}
    async with httpx.AsyncClient(timeout=10.0, headers=headers) as client:
        try:
            resp = await client.get(url)
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail=f"Lichess user '{username}' not found.")
            resp.raise_for_status()
            lines = resp.text.strip().split("\n")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to fetch Lichess games: {str(e)}") from e

        import json
        results: List[UserGameImport] = []
        for line in lines:
            if not line.strip():
                continue
            try:
                g = json.loads(line)
                pgn = g.get("pgn", "")
                players = g.get("players", {})
                w = players.get("white", {})
                b = players.get("black", {})
                winner = g.get("winner", "draw")
                
                results.append(
                    UserGameImport(
                        url=f"https://lichess.org/{g.get('id', '')}",
                        pgn=pgn,
                        white=f"{w.get('user', {}).get('name', 'White')} ({w.get('rating', '?')})",
                        black=f"{b.get('user', {}).get('name', 'Black')} ({b.get('rating', '?')})",
                        result=f"Winner: {winner}",
                        time_control=g.get("speed", "blitz"),
                        date=str(g.get("createdAt", "")),
                    )
                )
            except Exception:
                continue

        return results
