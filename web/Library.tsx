import { useEffect, useState, type ReactNode } from "react";
import {
  ArrowUpRight,
  Building2,
  CalendarDays,
  Clock,
  Gamepad2,
  LibraryBig,
  Lock,
  Monitor,
  Search,
  Star,
  Tags,
  X,
} from "lucide-react";
import { Cover, look } from "./Cover";
import { basis, type Feed } from "./Forecast";
import type { GameRow } from "./Research";
import { hours, type SteamInfo } from "./steamInfo";

type Speed = { low: number; high: number; from: string };
type Result = { version: number; game: number; fps: number; preset: string };
type Props = {
  games: GameRow[];
  results: Result[];
  build?: { id: number; spec: { name: string; gpu: string } };
  steam?: SteamInfo;
  query: string;
  search: (text: string) => void;
  request: (path: string) => Promise<Feed>;
  favourites: number[];
  star: (id: number, on: boolean) => void;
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
  steam,
  query,
  search,
  request,
  favourites,
  star,
  add,
}: Props) {
  const [feed, set] = useState<Feed>();
  const [category, pick] = useState("");
  const [preset, choose] = useState("High");
  const [order, sort] = useState("title");
  const [open, show] = useState(0);
  const [view, setView] = useState(
    () => localStorage.getItem("library") ?? "covers",
  );
  const played = (g: GameRow) => steam?.owned[g.id];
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
            : category === "favourite"
              ? favourites.includes(g.id)
              : category === "steam"
                ? !!played(g)
                : g.category === category)) &&
        `${g.title} ${g.category} ${g.details?.genre ?? ""}`
          .toLowerCase()
          .includes(typed),
    )
    .sort((a, b) =>
      order === "fps"
        ? middle(b) - middle(a)
        : order === "played"
          ? (played(b)?.minutes ?? -1) - (played(a)?.minutes ?? -1)
          : order === "released"
            ? (b.details?.released ?? "").localeCompare(
                a.details?.released ?? "",
              )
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
            {steam?.linked && <option value="played">Most played</option>}
          </select>
        </label>
        {add}
      </div>
      <div className="chips">
        <button aria-pressed={!category} onClick={() => pick("")}>
          <Gamepad2 size={16} />
          All
        </button>
        {favourites.length > 0 && (
          <button
            aria-pressed={category === "favourite"}
            onClick={() => pick("favourite")}
          >
            <Star size={16} />
            Favourites
          </button>
        )}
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
        {!!steam?.total && (
          <button
            aria-pressed={category === "steam"}
            onClick={() => pick("steam")}
          >
            <LibraryBig size={16} />
            Owned on Steam
          </button>
        )}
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
      <div className="row">
        <p role="status">
          {shown.length} {shown.length === 1 ? "game" : "games"}
          {build && `, average FPS on ${build.spec.name} at ${preset}`}
        </p>
        <div className="switch">
          {["covers", "table"].map((v) => (
            <button
              key={v}
              aria-pressed={view === v}
              onClick={() => {
                setView(v);
                localStorage.setItem("library", v);
              }}
            >
              {v === "covers" ? "Covers" : "Table"}
            </button>
          ))}
        </div>
      </div>
      {!shown.length && <p>No games match this view.</p>}
      {view === "covers" ? (
        <div className="covers">
          {shown.map((g) => {
            const v = speeds.get(g.id);
            const time = played(g);
            return (
              <button className="tile" key={g.id} onClick={() => show(g.id)}>
                <Cover game={g} />
                {favourites.includes(g.id) && (
                  <span className="starred">
                    <Star
                      size={16}
                      fill="currentColor"
                      aria-label="Favourite"
                    />
                  </span>
                )}
                <div className="fps">
                  {v ? (
                    <>
                      <b>{range(v)}</b> FPS
                    </>
                  ) : (
                    "No FPS yet"
                  )}
                </div>
                <strong>{g.title}</strong>
                <em>
                  {[
                    time && `${hours(time.minutes)} played`,
                    g.status === "pending" && "Private, awaiting review",
                    g.status === "private" && "Private",
                    !time && (g.details?.genre || g.category),
                  ]
                    .filter(Boolean)
                    .join(", ")}
                </em>
              </button>
            );
          })}
        </div>
      ) : (
        <div className="scroll">
          <table className="games">
            <thead>
              <tr>
                <th>Game</th>
                <th>Average FPS</th>
                <th>Evidence</th>
                <th>Genre</th>
                <th>Released</th>
                {steam?.linked && <th>Played</th>}
              </tr>
            </thead>
            <tbody>
              {shown.map((g) => {
                const v = speeds.get(g.id);
                const time = played(g);
                return (
                  <tr key={g.id}>
                    <td>
                      <button onClick={() => show(g.id)}>{g.title}</button>
                    </td>
                    <td>{v ? <b>{range(v)}</b> : "None yet"}</td>
                    <td>{v?.from}</td>
                    <td>{g.details?.genre || g.category}</td>
                    <td>{g.details?.released}</td>
                    {steam?.linked && (
                      <td>{time ? hours(time.minutes) : "Not owned"}</td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {chosen && (
        <GameDialog
          game={chosen}
          speeds={presets.map((p) => [p, speed(chosen.id, p, own, feed)])}
          pc={build?.spec.name}
          played={played(chosen)}
          favourite={favourites.includes(chosen.id)}
          star={(on) => star(chosen.id, on)}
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
  played,
  favourite,
  star,
  close,
}: {
  game: GameRow;
  speeds: [string, Speed | undefined][];
  pc?: string;
  played?: SteamInfo["owned"][string];
  favourite: boolean;
  star: (on: boolean) => void;
  close: () => void;
}) {
  const d = g.details ?? {};
  const known = speeds.filter(([, v]) => v) as [string, Speed][];
  const facts = [
    [Tags, "Genre", d.genre || g.category],
    [CalendarDays, "Released", d.released],
    [Building2, "Developer", d.developer],
    [Monitor, "Runs on", d.platforms],
    [Clock, "Played on Steam", played && hours(played.minutes)],
    [
      CalendarDays,
      "Last played",
      played?.played && new Date(played.played * 1000).toLocaleDateString(),
    ],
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
        <button aria-pressed={favourite} onClick={() => star(!favourite)}>
          <Star size={16} fill={favourite ? "currentColor" : "none"} />
          Favourite
        </button>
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
        <h3>{pc ? `Average FPS on ${pc}` : "Average FPS"}</h3>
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
              <details key={k} open>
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
