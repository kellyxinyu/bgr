import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import QueryHistory, QuerySession, get_db
from app.models.schemas import QueryRequest, QueryResponse, SessionInfo
from app.services.cache import get_cached_answer, set_cached_answer
from app.services.inference import answer_question

router = APIRouter(prefix="/query", tags=["query"])

SESSION_HISTORY_LIMIT = 3


async def _get_or_create_session(
    db: AsyncSession, token: str | None, game_id: int | None, version_id: int | None
) -> QuerySession:
    if token:
        stmt = select(QuerySession).where(QuerySession.session_token == token)
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()
        if session:
            if game_id is not None:
                session.game_id = game_id
            if version_id is not None:
                session.version_id = version_id
            return session

    session = QuerySession(
        session_token=token or secrets.token_urlsafe(32),
        game_id=game_id,
        version_id=version_id,
    )
    db.add(session)
    await db.flush()
    return session


async def _recent_qas(db: AsyncSession, session_id: int) -> list[tuple[str, str]]:
    stmt = (
        select(QueryHistory)
        .where(QueryHistory.session_id == session_id)
        .order_by(QueryHistory.created_at.desc())
        .limit(SESSION_HISTORY_LIMIT)
    )
    result = await db.execute(stmt)
    rows = result.scalars().all()
    return [(r.question, r.answer) for r in reversed(rows)]


@router.post("/", response_model=QueryResponse)
async def ask_question(req: QueryRequest, db: AsyncSession = Depends(get_db)):
    version_id = req.version_id
    game_id = req.game_id

    cached = await get_cached_answer(req.question, version_id=version_id, game_id=game_id)
    if cached:
        session = await _get_or_create_session(db, req.session_token, game_id, version_id)
        await db.commit()
        return QueryResponse(session_token=session.session_token, **cached)

    session = await _get_or_create_session(db, req.session_token, game_id, version_id)
    version_id = version_id or session.version_id
    game_id = game_id or session.game_id

    if not version_id and not game_id:
        raise HTTPException(
            status_code=400,
            detail="Please select a game or version before asking a question.",
        )

    recent = await _recent_qas(db, session.id)

    result = await answer_question(
        db, req.question, version_id=version_id, game_id=game_id, recent_qas=recent
    )

    history_entry = QueryHistory(
        session_id=session.id,
        question=req.question,
        answer=result["answer"],
        confidence_level=result["confidence_level"],
    )
    db.add(history_entry)
    await db.commit()

    response_data = {**result, "session_token": session.session_token}
    await set_cached_answer(req.question, result, version_id=version_id, game_id=game_id)

    return QueryResponse(**response_data)


@router.get("/session/{session_token}", response_model=SessionInfo)
async def get_session(session_token: str, db: AsyncSession = Depends(get_db)):
    stmt = select(QuerySession).where(QuerySession.session_token == session_token)
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    recent = await _recent_qas(db, session.id)
    return SessionInfo(
        session_token=session.session_token,
        game_id=session.game_id,
        version_id=session.version_id,
        recent_questions=[q for q, _ in recent],
    )
