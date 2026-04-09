"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import {
  Search,
  Send,
  Camera,
  Dice5,
  BookOpen,
  ChevronDown,
  Loader2,
  AlertTriangle,
  CheckCircle2,
  Lightbulb,
  Coins,
} from "lucide-react";
import {
  askQuestion,
  ocrCardLookup,
  searchGames,
  type Game,
  type GameVersion,
  type QueryResponse,
} from "@/lib/api";
import clsx from "clsx";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  confidenceLevel?: number;
  confidenceLabel?: string;
  citations?: { page: number | null; section: string | null; excerpt: string }[];
  logicChain?: string | null;
  houseRuleSuggestion?: string | null;
}

export default function Home() {
  const [games, setGames] = useState<Game[]>([]);
  const [selectedGame, setSelectedGame] = useState<Game | null>(null);
  const [selectedVersion, setSelectedVersion] = useState<GameVersion | null>(null);
  const [gameSearch, setGameSearch] = useState("");
  const [showGamePicker, setShowGamePicker] = useState(true);

  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionToken, setSessionToken] = useState<string | undefined>();
  const [error, setError] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  useEffect(() => {
    searchGames().then(setGames).catch(() => {});
  }, []);

  const filteredGames = games.filter((g) =>
    g.name.toLowerCase().includes(gameSearch.toLowerCase())
  );

  const handleSelectGame = (game: Game) => {
    setSelectedGame(game);
    setSelectedVersion(null);
    if (game.versions.length === 1) {
      setSelectedVersion(game.versions[0]);
      setShowGamePicker(false);
    }
  };

  const handleSelectVersion = (version: GameVersion) => {
    setSelectedVersion(version);
    setShowGamePicker(false);
  };

  const handleSend = async () => {
    if (!input.trim() || loading) return;
    const question = input.trim();
    setInput("");
    setError(null);

    const userMsg: Message = { id: crypto.randomUUID(), role: "user", content: question };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const resp = await askQuestion(
        question,
        sessionToken,
        selectedVersion?.id,
        selectedGame?.id
      );
      setSessionToken(resp.session_token);
      const assistantMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: resp.answer,
        confidenceLevel: resp.confidence_level,
        confidenceLabel: resp.confidence_label,
        citations: resp.citations,
        logicChain: resp.logic_chain,
        houseRuleSuggestion: resp.house_rule_suggestion,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      setError(err.message || "Failed to get an answer.");
    } finally {
      setLoading(false);
    }
  };

  const handleCameraCapture = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setLoading(true);

    const userMsg: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: `[Camera capture: ${file.name}]`,
    };
    setMessages((prev) => [...prev, userMsg]);

    try {
      const resp = await ocrCardLookup(
        file,
        sessionToken,
        selectedVersion?.id,
        selectedGame?.id
      );
      setSessionToken(resp.query_response.session_token);
      const assistantMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: `**Detected text:** ${resp.extracted_text}\n\n${resp.query_response.answer}`,
        confidenceLevel: resp.query_response.confidence_level,
        confidenceLabel: resp.query_response.confidence_label,
        citations: resp.query_response.citations,
        logicChain: resp.query_response.logic_chain,
        houseRuleSuggestion: resp.query_response.house_rule_suggestion,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      setError(err.message || "OCR failed.");
    } finally {
      setLoading(false);
    }
  };

  const coinFlip = () => {
    const result = Math.random() < 0.5 ? "Heads" : "Tails";
    const msg: Message = {
      id: crypto.randomUUID(),
      role: "assistant",
      content: `**Coin Flip:** ${result} ${result === "Heads" ? "👑" : "🪙"}`,
    };
    setMessages((prev) => [...prev, msg]);
  };

  const confidenceBadge = (level?: number, label?: string) => {
    if (!level) return null;
    const cls =
      level === 1 ? "badge-direct" : level === 2 ? "badge-inference" : "badge-ambiguity";
    const Icon = level === 1 ? CheckCircle2 : level === 2 ? Lightbulb : AlertTriangle;
    return (
      <span className={clsx("inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium", cls)}>
        <Icon className="h-3 w-3" />
        {label}
      </span>
    );
  };

  return (
    <div className="flex h-screen flex-col">
      {/* Header */}
      <header className="flex items-center justify-between border-b border-white/10 bg-surface-light px-4 py-3">
        <div className="flex items-center gap-3">
          <Dice5 className="h-7 w-7 text-surface-accent" />
          <h1 className="text-lg font-bold tracking-tight">Rule Assistant</h1>
        </div>
        <button
          onClick={() => setShowGamePicker((v) => !v)}
          className="flex items-center gap-2 rounded-lg border border-white/10 bg-surface px-3 py-1.5 text-sm transition hover:border-surface-accent/50"
        >
          <BookOpen className="h-4 w-4" />
          {selectedGame ? (
            <span>
              {selectedGame.name}
              {selectedVersion && ` — ${selectedVersion.version_label}`}
            </span>
          ) : (
            "Select a game"
          )}
          <ChevronDown className="h-3 w-3" />
        </button>
      </header>

      {/* Game Picker Dropdown */}
      {showGamePicker && (
        <div className="border-b border-white/10 bg-surface-light p-4">
          <div className="mx-auto max-w-2xl">
            <div className="relative mb-3">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                placeholder="Search games..."
                value={gameSearch}
                onChange={(e) => setGameSearch(e.target.value)}
                className="w-full rounded-lg border border-white/10 bg-surface py-2 pl-10 pr-4 text-sm text-gray-100 placeholder-gray-500 outline-none focus:border-surface-accent/50"
              />
            </div>
            {filteredGames.length === 0 ? (
              <p className="text-center text-sm text-gray-500">No games found. The scraper may still be indexing.</p>
            ) : (
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-4">
                {filteredGames.map((game) => (
                  <button
                    key={game.id}
                    onClick={() => handleSelectGame(game)}
                    className={clsx(
                      "rounded-lg border p-3 text-left text-sm transition",
                      selectedGame?.id === game.id
                        ? "border-surface-accent bg-surface-accent/10"
                        : "border-white/10 bg-surface hover:border-surface-accent/30"
                    )}
                  >
                    <p className="font-medium">{game.name}</p>
                    <p className="mt-0.5 text-xs text-gray-500">
                      {game.versions.length} version{game.versions.length !== 1 ? "s" : ""}
                    </p>
                  </button>
                ))}
              </div>
            )}
            {selectedGame && selectedGame.versions.length > 1 && (
              <div className="mt-3">
                <p className="mb-2 text-xs font-medium uppercase tracking-wider text-gray-500">
                  Select Version
                </p>
                <div className="flex flex-wrap gap-2">
                  {selectedGame.versions.map((v) => (
                    <button
                      key={v.id}
                      onClick={() => handleSelectVersion(v)}
                      className={clsx(
                        "rounded-lg border px-3 py-1.5 text-sm transition",
                        selectedVersion?.id === v.id
                          ? "border-surface-accent bg-surface-accent/10"
                          : "border-white/10 hover:border-surface-accent/30"
                      )}
                    >
                      {v.version_label} ({v.language.toUpperCase()})
                      {v.edition_year && ` — ${v.edition_year}`}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Messages */}
      <main className="flex-1 overflow-y-auto p-4">
        <div className="mx-auto max-w-2xl space-y-4">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center py-20 text-center">
              <Dice5 className="mb-4 h-16 w-16 text-surface-card" />
              <h2 className="text-xl font-semibold text-gray-300">Ask about any rule</h2>
              <p className="mt-2 max-w-md text-sm text-gray-500">
                Select a game above, then ask a question. You can also snap a photo of a card
                using the camera button.
              </p>
            </div>
          )}

          {messages.map((msg) => (
            <div
              key={msg.id}
              className={clsx(
                "rounded-xl px-4 py-3",
                msg.role === "user"
                  ? "ml-auto max-w-[80%] bg-surface-card text-gray-100"
                  : "mr-auto max-w-[90%] border border-white/5 bg-surface-light"
              )}
            >
              {msg.role === "assistant" && msg.confidenceLevel && (
                <div className="mb-2">{confidenceBadge(msg.confidenceLevel, msg.confidenceLabel)}</div>
              )}
              <div className="prose prose-invert prose-sm max-w-none whitespace-pre-wrap">
                {msg.content}
              </div>

              {msg.logicChain && (
                <details className="mt-3 rounded-lg border border-white/5 bg-surface/50 p-2">
                  <summary className="cursor-pointer text-xs font-medium text-yellow-400">
                    Logic Chain
                  </summary>
                  <p className="mt-1 text-xs text-gray-400">{msg.logicChain}</p>
                </details>
              )}

              {msg.houseRuleSuggestion && (
                <div className="mt-3 flex items-start gap-2 rounded-lg border border-red-800/30 bg-red-900/10 p-2">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
                  <div>
                    <p className="text-xs font-medium text-red-300">House Rule Suggestion</p>
                    <p className="text-xs text-gray-400">{msg.houseRuleSuggestion}</p>
                    <button
                      onClick={coinFlip}
                      className="mt-1 inline-flex items-center gap-1 text-xs text-surface-accent hover:underline"
                    >
                      <Coins className="h-3 w-3" /> Quick Coin Flip
                    </button>
                  </div>
                </div>
              )}

              {msg.citations && msg.citations.length > 0 && (
                <div className="mt-3 space-y-1">
                  <p className="text-xs font-medium text-gray-500">Sources:</p>
                  {msg.citations.map((c, i) => (
                    <div key={i} className="rounded border border-white/5 bg-surface/50 p-2 text-xs text-gray-400">
                      {c.page && <span className="font-medium text-gray-300">p.{c.page}</span>}
                      {c.section && <span className="ml-1 text-gray-500">({c.section})</span>}
                      <span className="ml-1">{c.excerpt}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-2 text-sm text-gray-500">
              <Loader2 className="h-4 w-4 animate-spin" />
              Looking up the rules...
            </div>
          )}

          {error && (
            <div className="rounded-lg border border-red-800/30 bg-red-900/10 p-3 text-sm text-red-300">
              {error}
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </main>

      {/* Input */}
      <footer className="border-t border-white/10 bg-surface-light p-4">
        <div className="mx-auto flex max-w-2xl items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            capture="environment"
            className="hidden"
            onChange={handleCameraCapture}
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={loading}
            className="rounded-lg border border-white/10 p-2.5 text-gray-400 transition hover:border-surface-accent/50 hover:text-surface-accent disabled:opacity-40"
            title="Snap a photo of a card"
          >
            <Camera className="h-5 w-5" />
          </button>

          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder={
              selectedGame
                ? `Ask about ${selectedGame.name} rules...`
                : "Select a game first..."
            }
            disabled={loading || !selectedGame}
            className="flex-1 rounded-lg border border-white/10 bg-surface px-4 py-2.5 text-sm text-gray-100 placeholder-gray-500 outline-none focus:border-surface-accent/50 disabled:opacity-40"
          />

          <button
            onClick={handleSend}
            disabled={loading || !input.trim()}
            className="rounded-lg bg-surface-accent p-2.5 text-white transition hover:bg-surface-accent/80 disabled:opacity-40"
          >
            <Send className="h-5 w-5" />
          </button>
        </div>
      </footer>
    </div>
  );
}
