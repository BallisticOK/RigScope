import { useEffect, useState, type FormEvent } from "react";

type Options = {
  enabled: boolean;
  days: number;
  pages: number;
  daily: number;
  concurrent: number;
  prefer: string[];
  exclude: string[];
  auto: boolean;
};
type Finding = {
  id: number;
  game: number;
  score: number;
  reasons: string[];
  details: Record<string, string | number | boolean | null>;
};
type Run = {
  id: number;
  title: string;
  kind: string;
  target: string;
  state: string;
  progress: string;
  updated: number;
};
type Change = {
  id: number;
  entity: string;
  target: number;
  changed: Record<string, [unknown, unknown]>;
  source: string;
  created: number;
};
type Overview = {
  options: Options;
  status: {
    worker: boolean;
    scheduled: number | null;
    reader: boolean;
    search: boolean;
    queued: number;
    estimates: number;
  };
  runs: Run[];
  findings: Finding[];
  changes: Change[];
};
export type GameDetails = {
  store?: string;
  developer?: string;
  publisher?: string;
  released?: string;
  description?: string;
  image?: string;
  genre?: string;
  platforms?: string;
  requirements?: { minimum?: string; recommended?: string };
};
export type GameRow = {
  id: number;
  title: string;
  url: string;
  category: string;
  status: string;
  store_id?: string | null;
  details?: GameDetails;
};
type System = Record<string, string | number | boolean | null>;
type Request = (path: string, body?: object) => Promise<any>;
type Props = {
  games: GameRow[];
  request: Request;
  reload: () => Promise<void>;
};

const when = (t: number) => new Date(t * 1000).toLocaleString();
const show = (v: unknown) => {
  const text = typeof v === "string" ? v : JSON.stringify(v);
  return !v ? "empty" : text.length > 90 ? text.slice(0, 90) + "…" : text;
};
const kinds: Record<string, string> = {
  page: "Read page",
  search: "Search",
  metadata: "Refresh details",
  recheck: "Recheck source",
};

export function ResearchAdmin({ games, request, reload }: Props) {
  const [data, set] = useState<Overview>();
  const [system, setSystem] = useState<System>();
  const [notice, tell] = useState("");
  const [busy, wait] = useState(false);
  const load = async () => {
    set(await request("admin/research"));
  };
  useEffect(() => {
    let closed = false;
    const tick = () =>
      load().catch((e) => {
        if (!closed) tell(e.message);
      });
    tick();
    request("admin/system")
      .then((s) => !closed && setSystem(s))
      .catch(() => {});
    const timer = window.setInterval(tick, 6000);
    return () => {
      closed = true;
      window.clearInterval(timer);
    };
  }, []);
  async function act(path: string, body: object, done: string) {
    wait(true);
    tell("");
    try {
      await request(path, body);
      tell(done);
      await Promise.all([load(), reload()]);
      return true;
    } catch (e) {
      tell((e as Error).message);
      return false;
    } finally {
      wait(false);
    }
  }
  if (!data)
    return (
      <section>
        <h2>Benchmark research</h2>
        <p role="status">{notice || "Loading research…"}</p>
      </section>
    );
  const { options: o, status } = data;
  const domains = (v: FormDataEntryValue | null) =>
    String(v ?? "")
      .split(/[\s,]+/)
      .filter(Boolean);
  return (
    <section className="stack reference">
      <h2>Benchmark research</h2>
      <div className="filters">
        <span className={"badge" + (status.worker ? "" : " warn")}>
          Worker {status.worker ? "running" : "not reporting"}
        </span>
        <span className={"badge" + (status.reader ? "" : " warn")}>
          Page reader {status.reader ? "ready" : "needs an AI provider"}
        </span>
        <span className={"badge" + (status.search ? "" : " warn")}>
          Search {status.search ? "ready" : "not configured"}
        </span>
        <span className="badge">{status.queued} jobs waiting</span>
        <span className="badge">{status.estimates} AI estimates waiting</span>
      </div>
      <p role="status">{notice}</p>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          const form = e.currentTarget;
          const ok = await act(
            "admin/research/runs",
            Object.fromEntries(new FormData(form)),
            "Page queued. Results appear below for review.",
          );
          if (ok) form.reset();
        }}
      >
        <p>
          Paste a benchmark article. RigScope reads it, keeps only results it
          can find word for word on the page, and waits for your review.
        </p>
        <div className="fields">
          <label>
            Game
            <select name="game">
              {games.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.title}
                </option>
              ))}
            </select>
          </label>
          <label>
            Article address
            <input name="url" type="url" required placeholder="https://" />
          </label>
        </div>
        <button className="primary" disabled={busy || !status.reader}>
          Read benchmarks
        </button>
      </form>

      <h2>Results to review ({data.findings.length})</h2>
      {!data.findings.length && <p>Nothing is waiting for review.</p>}
      {data.findings.map((f) => (
        <FindingForm
          key={f.id}
          finding={f}
          title={games.find((g) => g.id === f.game)?.title ?? "Game"}
          busy={busy}
          act={act}
        />
      ))}

      <details>
        <summary>Jobs ({data.runs.length} most recent)</summary>
        {data.runs.map((r) => (
          <div className="line" key={r.id}>
            <div className="row">
              <div className="gameInfo">
                <strong>
                  {kinds[r.kind]} · {r.title}
                </strong>
                <p>{r.target}</p>
                <small>
                  {r.state} · {r.progress} · {when(r.updated)}
                </small>
              </div>
              {["queued", "running", "failed", "cancelled"].includes(
                r.state,
              ) && (
                <button
                  disabled={busy}
                  onClick={() => {
                    const action = ["queued", "running"].includes(r.state)
                      ? "cancel"
                      : "retry";
                    act(
                      `admin/research/runs/${r.id}/${action}`,
                      {},
                      "Updated.",
                    );
                  }}
                >
                  {["queued", "running"].includes(r.state) ? "Cancel" : "Retry"}
                </button>
              )}
            </div>
          </div>
        ))}
      </details>

      <details>
        <summary>Schedule and sources</summary>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            act(
              "admin/research/settings",
              {
                enabled: f.has("enabled"),
                auto: f.has("auto"),
                ...Object.fromEntries(
                  ["days", "pages", "daily", "concurrent"].map((k) => [
                    k,
                    Number(f.get(k)),
                  ]),
                ),
                prefer: domains(f.get("prefer")),
                exclude: domains(f.get("exclude")),
              },
              "Research settings saved.",
            );
          }}
        >
          <label className="row">
            <input name="enabled" type="checkbox" defaultChecked={o.enabled} />
            Run on a schedule: recheck sources, refresh store details and search
            for new benchmarks
          </label>
          <div className="fields">
            {(
              [
                ["days", "Days between runs", 90],
                ["daily", "Most jobs per run", 500],
                ["pages", "Pages per search", 20],
                ["concurrent", "Jobs at once", 4],
              ] as const
            ).map(([k, label, max]) => (
              <label key={k}>
                {label}
                <input
                  name={k}
                  type="number"
                  min={1}
                  max={max}
                  required
                  defaultValue={o[k]}
                />
              </label>
            ))}
            <label>
              Preferred sites
              <textarea
                name="prefer"
                defaultValue={o.prefer.join("\n")}
                placeholder="example.com"
              />
            </label>
            <label>
              Excluded sites
              <textarea name="exclude" defaultValue={o.exclude.join("\n")} />
            </label>
          </div>
          <label className="row">
            <input name="auto" type="checkbox" defaultChecked={o.auto} />
            Publish complete native results that score 85 or more without review
          </label>
          <button className="primary" disabled={busy}>
            Save settings
          </button>
          {status.scheduled && <small>Last run {when(status.scheduled)}</small>}
        </form>
      </details>

      <details>
        <summary>Change history</summary>
        {!data.changes.length && <p>No recorded changes yet.</p>}
        {data.changes.map((c) => (
          <div className="line" key={c.id}>
            <strong>
              {c.entity === "game"
                ? (games.find((g) => g.id === c.target)?.title ?? "Game")
                : "Benchmark #" + c.target}
            </strong>
            {Object.entries(c.changed).map(([k, [a, b]]) => (
              <p key={k}>
                {k}: {show(a)} → {show(b)}
              </p>
            ))}
            <small>
              {when(c.created)} · {c.source}
            </small>
          </div>
        ))}
      </details>

      {system && (
        <details>
          <summary>System status</summary>
          <table>
            <tbody>
              {(
                [
                  ["Database", system.database],
                  [
                    "Database size",
                    system.bytes
                      ? (Number(system.bytes) / 1e6).toFixed(1) + " MB"
                      : "Not reported",
                  ],
                  ["Schema version", system.schema],
                  ["Accounts", system.users],
                  ["Registration", system.registration],
                  ["AI provider", system.ai ? "Configured" : "Off"],
                  ["Failed jobs", system.failed],
                ] as [string, string | number][]
              ).map(([k, v]) => (
                <tr key={k}>
                  <th>{k}</th>
                  <td>{v}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      )}
    </section>
  );
}

function FindingForm({
  finding: f,
  title,
  busy,
  act,
}: {
  finding: Finding;
  title: string;
  busy: boolean;
  act: (path: string, body: object, done: string) => Promise<boolean>;
}) {
  const d = f.details;
  const input = (name: string, label: string, extra: object = {}) => (
    <label key={name}>
      {label}
      <input name={name} defaultValue={String(d[name] ?? "")} {...extra} />
    </label>
  );
  return (
    <details>
      <summary>
        {title} · {d.gpu} · {d.cpu} · {d.fps} FPS · evidence {f.score}/100
      </summary>
      {d.source ? (
        <>
          <blockquote>{d.quote}</blockquote>
          <a href={String(d.source)} target="_blank" rel="noopener noreferrer">
            {String(d.source)} ↗
          </a>
        </>
      ) : (
        <p>Submitted by a member from their own saved PC.</p>
      )}
      <ul>
        {f.reasons.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const body = Object.fromEntries(
            [...new FormData(e.currentTarget)].filter(
              ([k, v]) => v || !["low1", "low01"].includes(k),
            ),
          );
          act(
            `admin/findings/${f.id}/approve`,
            { ...body, game: f.game, source: d.source },
            "Published for matching builds.",
          );
        }}
      >
        <div className="fields">
          {input("cpu", "CPU", { required: true })}
          {input("gpu", "GPU and VRAM", { required: true })}
          {input("memory", "RAM", { required: true })}
          {input("resolution", "Resolution", { required: true })}
          <label>
            Preset
            <select
              name="preset"
              defaultValue={String(d.preset ?? "")}
              required
            >
              <option value="" disabled>
                Not stated
              </option>
              {["Low", "Medium", "High", "Ultra"].map((p) => (
                <option key={p}>{p}</option>
              ))}
            </select>
          </label>
          {input("fps", "Average FPS", {
            required: true,
            type: "number",
            step: "any",
          })}
          {input("low1", "1% low", { type: "number", step: "any" })}
          {input("low01", "0.1% low", { type: "number", step: "any" })}
          {input("published", "Published", { type: "date", required: true })}
          {input("version", "Game version")}
          {input("driver", "Driver")}
          {input("method", "Test scene and method", {
            required: true,
            maxLength: 160,
          })}
        </div>
        <label className="row">
          <input name="native" type="checkbox" value="confirmed" required />I
          reviewed this result. It is native, with RT, upscaling and frame
          generation off.
        </label>
        <div className="row">
          <button className="primary" disabled={busy}>
            Approve result
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() =>
              act(`admin/findings/${f.id}/reject`, {}, "Result rejected.")
            }
          >
            Reject
          </button>
        </div>
      </form>
    </details>
  );
}

const blank: GameRow = {
  id: 0,
  title: "",
  url: "",
  category: "",
  status: "global",
  details: {},
};

export function GameAdmin({ games, request, reload }: Props) {
  const [draft, edit] = useState<GameRow>();
  const [missing, setMissing] = useState<string[]>([]);
  const [notice, tell] = useState("");
  const [busy, wait] = useState(false);
  async function attempt(work: () => Promise<void>) {
    wait(true);
    tell("");
    try {
      await work();
    } catch (e) {
      tell((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const lookup = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const url = String(new FormData(e.currentTarget).get("url"));
    attempt(async () => {
      const found = await request("admin/games/preview", { url });
      const { title, store_id, missing, url: address, ...details } = found;
      setMissing(missing);
      edit({ ...blank, title, store_id, url: address, details });
    });
  };
  const save = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const { minimum, recommended, ...body } = Object.fromEntries(
      new FormData(e.currentTarget),
    );
    attempt(async () => {
      await request(
        "admin/games/save" + (draft!.id ? "?gid=" + draft!.id : ""),
        {
          ...body,
          store_id: draft!.store_id ?? null,
          requirements: {
            ...(minimum ? { minimum } : {}),
            ...(recommended ? { recommended } : {}),
          },
        },
      );
      edit(undefined);
      tell("Game saved.");
      await reload();
    });
  };
  const d = draft?.details ?? {};
  const field = (
    name: keyof GameDetails,
    label: string,
    extra: object = {},
  ) => (
    <label>
      {label}
      <input name={name} defaultValue={String(d[name] ?? "")} {...extra} />
    </label>
  );
  return (
    <section className="stack">
      <h2>Import and edit games</h2>
      <p role="status">{notice}</p>
      <form onSubmit={lookup}>
        <label>
          Store or official page
          <input
            name="url"
            type="url"
            required
            placeholder="https://store.steampowered.com/app/…"
          />
        </label>
        <button disabled={busy}>{busy ? "Working…" : "Look up game"}</button>
      </form>
      <label>
        Edit a published game
        <select
          value={draft?.id ?? 0}
          onChange={(e) => {
            setMissing([]);
            edit(games.find((g) => g.id === Number(e.target.value)));
          }}
        >
          <option value={0}>Choose a game</option>
          {games.map((g) => (
            <option key={g.id} value={g.id}>
              {g.title}
            </option>
          ))}
        </select>
      </label>
      {draft && (
        <form key={draft.id + draft.url} onSubmit={save}>
          {missing.length > 0 && (
            <p>
              Not found on the page: {missing.join(", ")}. Fill these in if you
              know them. Empty fields stay empty.
            </p>
          )}
          {d.image && <img className="cover" src={d.image} alt="" />}
          <div className="fields">
            <label>
              Title
              <input name="title" required defaultValue={draft.title} />
            </label>
            <label>
              Category
              <input name="category" defaultValue={draft.category} />
            </label>
            {field("store", "Store")}
            {field("developer", "Developer")}
            {field("publisher", "Publisher")}
            {field("released", "Release date", { type: "date" })}
            {field("genre", "Genre")}
            {field("platforms", "Operating systems")}
          </div>
          <label>
            Link
            <input name="url" type="url" defaultValue={draft.url} />
          </label>
          <input type="hidden" name="image" value={d.image ?? ""} />
          <label>
            Description
            <textarea
              name="description"
              maxLength={1000}
              defaultValue={d.description}
            />
          </label>
          {(["minimum", "recommended"] as const).map((k) => (
            <label key={k}>
              {k} requirements
              <textarea
                name={k}
                maxLength={1500}
                defaultValue={d.requirements?.[k]}
              />
            </label>
          ))}
          <div className="row">
            <button className="primary" disabled={busy}>
              {draft.id ? "Save changes" : "Publish imported game"}
            </button>
            <button type="button" onClick={() => edit(undefined)}>
              Close
            </button>
          </div>
        </form>
      )}
      {!!draft?.id && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const into = Number(new FormData(e.currentTarget).get("into"));
            attempt(async () => {
              await request(`admin/games/${draft.id}/merge`, { into });
              edit(undefined);
              tell("Games merged. Results moved to the remaining title.");
              await reload();
            });
          }}
        >
          <label>
            Merge “{draft.title}” into
            <select name="into" required defaultValue="">
              <option value="" disabled>
                Choose the game to keep
              </option>
              {games
                .filter((g) => g.id !== draft.id)
                .map((g) => (
                  <option key={g.id} value={g.id}>
                    {g.title}
                  </option>
                ))}
            </select>
          </label>
          <label className="row">
            <input type="checkbox" required />
            Remove “{draft.title}” and keep its results under the other game
          </label>
          <button disabled={busy}>Merge games</button>
        </form>
      )}
    </section>
  );
}

export function GameDetail({ game: g }: { game: GameRow }) {
  const d = g.details ?? {};
  const facts = [
    ["Developer", d.developer],
    ["Publisher", d.publisher],
    ["Released", d.released],
    ["Genre", d.genre],
    ["Runs on", d.platforms],
  ].filter(([, v]) => v);
  if (!facts.length && !d.description) return null;
  return (
    <details>
      <summary>Details</summary>
      {d.image && (
        <img className="cover" src={d.image} alt={g.title} loading="lazy" />
      )}
      <p>{d.description}</p>
      {facts.map(([k, v]) => (
        <p key={k}>
          {k}: {v}
        </p>
      ))}
      {(["minimum", "recommended"] as const).map(
        (k) => d.requirements?.[k] && <p key={k}>{d.requirements[k]}</p>,
      )}
    </details>
  );
}
