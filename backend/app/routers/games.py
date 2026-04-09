from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.database import Game, GameVersion, get_db
from app.models.schemas import GameOut, GameVersionOut

router = APIRouter(prefix="/games", tags=["games"])


@router.get("/", response_model=list[GameOut])
async def list_games(
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Game).options(selectinload(Game.versions))
    if search:
        stmt = stmt.where(Game.name.ilike(f"%{search}%"))
    stmt = stmt.order_by(Game.name)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{game_id}", response_model=GameOut)
async def get_game(game_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(Game).options(selectinload(Game.versions)).where(Game.id == game_id)
    result = await db.execute(stmt)
    game = result.scalar_one_or_none()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    return game


@router.get("/{game_id}/versions", response_model=list[GameVersionOut])
async def list_versions(game_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(GameVersion).where(GameVersion.game_id == game_id).order_by(GameVersion.edition_year.desc())
    result = await db.execute(stmt)
    return result.scalars().all()
