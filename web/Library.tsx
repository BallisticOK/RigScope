import { useEffect, useState, type ReactNode } from "react";
import {
  ArrowUpRight,
  Building2,
  CalendarDays,
  Gamepad2,
  Gauge,
  Lock,
  Monitor,
  Search,
  Tags,
  X,
} from "lucide-react";
import { Cover, look } from "./Cover";
import { basis, type Feed } from "./Forecast";
import type { GameRow } from "./Research";

type Speed = { low: number; high: number; from: string };
type Result = { version: number; game: number; fps: number; preset: string };
type Props = {
  games: GameRow[];
  results: Result[];
  build?: { id: number; spec: { name: string; gpu: string } };
  query: string;
  search: (text: string) => void;
  request: (path: string) => Promise<Feed>;
  add: ReactNode;
};
const presets = ["Low", "Medium", "High", "Ultra"];

/** Best evidence for one game: own result, reviewed test, player reports, AI. */
function speed(
  id: number,
  preset: string,
  own: Result[],
  feed?: Feed,
): Speed | undefined {
  const wanted = (r: { game: number; preset: string }) =>
    r.game === id && r.preset.toLowerCase() === preset.toLowerCase();
  const mine = own.find(wanted);
  if (mine) return { low: mine.fps, high: mine.fps, from: "Your result" };
  const tests = (feed?.matches ?? []).filter(wanted).map((r) => r.fps);
  if (tests.length)
    return {
      low: Math.min(...tests),
      high: Math.max(...tests),
      from: "Reviewed test",
    };
  const reports = feed?.community?.find(wanted);
  if (reports)
    return { low: reports.low, high: reports.high, from: "Player reports" };
  const guess = feed?.items.find((r) => wanted(r) && r.state === "ready");
  const p = guess?.prediction;
  if (p?.low && p.high)
    return {
      low: p.low,
      high: p.high,
      from: p.basis ? basis[p.basis] : "AI range",
    };
}
const range = (v: Speed) => (v.low === v.high ? v.low : `${v.low}–${v.high}`);

export function Library({
  games,
  results,
  build,
  query,
  search,
  request,
  add,
}: Props) {
  const [feed, set] = useState<Feed>();
  const [category, pick] = useState("");
  const [preset, choose] = useState("High");
  const [order, sort] = useState("title");
  const [open, show] = useState(0);
  useEffect(() => {
    let closed = false;
    set(undefined);
    if (build)
      request("estimates/" + build.id)
        .then((r) => !closed && set(r))
        .catch(() => {});
    return () => {
      closed = true;
    };
  }, [build?.id]);

  const own = results.filter((r) => r.version === build?.id);
  const speeds = new Map(
    games.map((g) => [g.id, speed(g.id, preset, own, feed)]),
  );
  const categories = [...new Set(games.map((g) => g.category))]
    .filter(Boolean)
    .sort();
  const hasPrivate = games.some((g) => g.status !== "global");
  const middle = (g: GameRow) => {
    const v = speeds.get(g.id);
    return v ? v.low + v.high : -1;
  };
  const typed = query.trim().toLowerCase();
  const shown = games
    .filter(
      (g) =>
        (!category ||
          (category === "private"
            ? g.status !== "global"
            : g.category === category)) &&
        `${g.title} ${g.category} ${g.details?.genre ?? ""}`
          .toLowerCase()
          .includes(typed),
    )
    .sort((a, b) =>
      order === "fps"
        ? middle(b) - middle(a)
        : order === "released"
          ? (b.details?.released ?? "").localeCompare(a.details?.released ?? "")
          : a.title.localeCompare(b.title),
    );
  const chosen = games.find((g) => g.id === open);
  return (
    <div className="library">
      <div className="libraryBar">
        <label className="search">
          <Search size={17} />
          <input
            aria-label="Search games"
            placeholder="Search games"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <label>
          Preset
          <select value={preset} onChange={(e) => choose(e.target.value)}>
            {presets.map((p) => (
              <option key={p}>{p}</option>
            ))}
          </select>
        </label>
        <label>
          Sort by
          <select value={order} onChange={(e) => sort(e.target.value)}>
            <option value="title">Name</option>
            <option value="fps">Highest FPS</option>
            <option value="released">Newest release</option>
          </select>
        </label>
        {add}
      </div>
      <div className="chips">
        <button aria-pressed={!category} onClick={() => pick("")}>
          <Gamepad2 size={16} />
          All
        </button>
        {categories.map((c) => {
          const { Icon } = look(c);
          return (
            <button
              key={c}
              aria-pressed={category === c}
              onClick={() => pick(c)}
            >
              <Icon size={16} />
              {c}
            </button>
          );
        })}
        {hasPrivate && (
          <button
            aria-pressed={category === "private"}
            onClick={() => pick("private")}
          >
            <Lock size={16} />
            Private
          </button>
        )}
      </div>
      <p role="status">
        {shown.length} {shown.length === 1 ? "game" : "games"}
        {build && ` · average FPS on ${build.spec.name} at ${preset}`}
      </p>
      {!shown.length && <p>No games match this view.</p>}
      <div className="covers">
        {shown.map((g) => {
          const { Icon } = look(g.category);
          const v = speeds.get(g.id);
          return (
            <button className="tile" key={g.id} onClick={() => show(g.id)}>
              <Cover game={g} />
              {v && <b className="fps">{range(v)} FPS</b>}
              <div className="gameInfo">
                <strong>{g.title}</strong>
                <em>
                  <Icon size={15} />
                  {g.details?.genre || g.category || "Game"}
                </em>
                {g.status !== "global" && (
                  <em>
                    <Lock size={15} />
                    {g.status === "pending"
                      ? "Private · awaiting review"
                      : "Private"}
                  </em>
                )}
              </div>
            </button>
          );
        })}
      </div>
      {chosen && (
        <GameDialog
          game={chosen}
          speeds={presets.map((p) => [p, speed(chosen.id, p, own, feed)])}
          pc={build?.spec.name}
          close={() => show(0)}
        />
      )}
    </div>
  );
}

function GameDialog({
  game: g,
  speeds,
  pc,
  close,
}: {
  game: GameRow;
  speeds: [string, Speed | undefined][];
  pc?: string;
  close: () => void;
}) {
  const d = g.details ?? {};
  const known = speeds.filter(([, v]) => v) as [string, Speed][];
  const facts = [
    [Tags, "Genre", d.genre || g.category],
    [CalendarDays, "Released", d.released],
    [Building2, "Developer", d.developer],
    [Monitor, "Runs on", d.platforms],
  ] as const;
  return (
    <dialog
      className="gameDialog"
      aria-label={g.title}
      ref={(el) => {
        if (el && !el.open) el.showModal();
      }}
      onClose={close}
      onClick={(e) => e.target === e.currentTarget && close()}
    >
      <Cover game={g} />
      <button className="close" aria-label="Close" onClick={close}>
        <X size={18} />
      </button>
      <div className="body">
        <h2>{g.title}</h2>
        {d.description && <p>{d.description}</p>}
        <div className="facts">
          {facts.map(
            ([Icon, label, value]) =>
              value && (
                <div key={label}>
                  <Icon size={18} />
                  <p>{label}</p>
                  {value}
                </div>
              ),
          )}
        </div>
        <h3>
          <Gauge size={18} />
          {pc ? `Average FPS on ${pc}` : "Average FPS"}
        </h3>
        {known.map(([p, v]) => (
          <div className="line row" key={p}>
            <div className="gameInfo">
              <strong>{p}</strong>
              <p>{v.from}</p>
            </div>
            <b>{range(v)} FPS</b>
          </div>
        ))}
        {!known.length && (
          <p>
            {pc
              ? "No FPS yet. Request an estimate from the Overview page."
              : "Add a PC to see FPS for this game."}
          </p>
        )}
        {(["minimum", "recommended"] as const).map(
          (k) =>
            d.requirements?.[k] && (
              <details key={k}>
                <summary>
                  {k === "minimum" ? "Minimum" : "Recommended"} requirements
                </summary>
                <p>{d.requirements[k]}</p>
              </details>
            ),
        )}
        {g.url && (
          <a
            className="button"
            href={g.url}
            target="_blank"
            rel="noopener noreferrer"
          >
            Open game page <ArrowUpRight size={14} />
          </a>
        )}
      </div>
    </dialog>
  );
}
