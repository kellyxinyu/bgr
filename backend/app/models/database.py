from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker
from pgvector.sqlalchemy import Vector

from app.config import get_settings

settings = get_settings()

_db_url = settings.database_url
if _db_url.startswith("postgresql://"):
    _db_url = _db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

engine = create_async_engine(_db_url, echo=False)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Game(Base):
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(512), nullable=False, index=True)
    slug = Column(String(512), unique=True, nullable=False)
    source_url = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    versions = relationship("GameVersion", back_populates="game", cascade="all, delete-orphan")


class GameVersion(Base):
    __tablename__ = "game_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    version_label = Column(String(256), nullable=False)
    edition_year = Column(Integer, nullable=True)
    language = Column(String(10), default="en")
    pdf_url = Column(Text, nullable=True)
    pdf_local_path = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    game = relationship("Game", back_populates="versions")
    chunks = relationship("RuleChunk", back_populates="version", cascade="all, delete-orphan")


class RuleChunk(Base):
    __tablename__ = "rule_chunks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    version_id = Column(Integer, ForeignKey("game_versions.id", ondelete="CASCADE"), nullable=False)
    page_number = Column(Integer, nullable=True)
    section_title = Column(String(512), nullable=True)
    content = Column(Text, nullable=False)
    image_path = Column(Text, nullable=True)
    embedding = Column(Vector(1536), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    version = relationship("GameVersion", back_populates="chunks")


class QuerySession(Base):
    __tablename__ = "query_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_token = Column(String(128), unique=True, nullable=False)
    game_id = Column(Integer, ForeignKey("games.id"), nullable=True)
    version_id = Column(Integer, ForeignKey("game_versions.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    history = relationship("QueryHistory", back_populates="session", cascade="all, delete-orphan")


class QueryHistory(Base):
    __tablename__ = "query_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("query_sessions.id", ondelete="CASCADE"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    confidence_level = Column(Integer, default=1)  # 1=Direct, 2=Inference, 3=Ambiguity
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("QuerySession", back_populates="history")


async def init_db():
    async with engine.begin() as conn:
        await conn.execute(
            func.text("CREATE EXTENSION IF NOT EXISTS vector")  # type: ignore[attr-defined]
        )
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncSession:  # type: ignore[misc]
    async with async_session() as session:
        yield session
