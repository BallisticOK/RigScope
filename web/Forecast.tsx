import { useState, useEffect, type FormEvent } from "react";
import { Cover } from "./Cover";
import type { GameDetails } from "./Research";

type Item = {
  game: number;
  preset: string;
  state: "queued" | "ready" | "failed" | "unknown";
  updated: number;
  previous?: {
    prediction: { low: number; high: number };
    updated: number;
  } | null;
  prediction: {
    low?: number;
    high?: number;
    limit?: string;
    cpu?: number[];
    gpu?: number[];
    revision?: number;
    reused?: string[];
    basis?: "direct" | "similar" | "inferred";
    sources?: { url: string; title: string; fps: number }[];
  };
};
type Reference = {
  game: number;
  cpu: string;
  gpu: string;
  memory: string;
  resolution: string;
  preset: string;
  fps: number;
  method: string;
  published: string;
  source: string | null;
  member?: boolean;
  low1?: number | null;
  low01?: number | null;
  trust?: string;
  differences?: string[];
};
export type Reviewed = {
  id: number;
  details: Reference;
  withdrawn: number | null;
  created: number;
  trust?: string;
  checked?: number | null;
};
export type Community = {
  game: number;
  preset: string;
  typical: number;
  low: number;
  high: number;
  limit: string;
  cpu_ceiling: number;
  gpu_ceiling: number;
  cpu: string;
  gpu: string;
  confidence: string;
  reasons: string[];
};
export type Feed = {
  enabled: boolean;
  matches?: Reference[];
  community?: Community[];
  comparable?: Reference[];
  items: Item[];
};
type Props = {
  version: number;
  cpu: string;
  gpu: string;
  memory: string;
  resolution: string;
  games: {
    id: number;
    title: string;
    category?: string;
    details?: GameDetails;
  }[];
  readOnly?: boolean;
  request: (path: string, body?: object) => Promise<Feed & { queued: number }>;
};

export const basis = {
  direct: "AI range · backed by tests of your GPU",
  similar: "AI range · based on similar web results",
  inferred: "AI range · no matching test found, treat as a guess",
};

export function Forecast({
  version,
  cpu,
  gpu,
  memory,
  resolution,
  games,
  readOnly,
  request,
}: Props) {
  const [feed, setFeed] = useState<Feed>();
  const [selection, select] = useState(0);
  const [preset, change] = useState("High");
  const [busy, setBusy] = useState(false);
  const [notice, show] = useState("");
  const [refresh, reload] = useState(0);
  useEffect(() => {
    let closed = false;
    let timer: number | undefined;
    async function poll() {
      try {
        const data = await request("estimates/" + version);
        if (closed) return;
        setFeed(data);
        if (data.enabled && data.items.some((r) => r.state === "queued"))
          timer = window.setTimeout(poll, 4000);
      } catch {
        if (!closed)
          show("Could not load estimates. Refresh the page to retry.");
      }
    }
    poll();
    return () => {
      closed = true;
      window.clearTimeout(timer);
    };
  }, [version, refresh]);
  async function start() {
    setBusy(true);
    show("");
    try {
      const reply = await request("estimates", {
        version,
        preset,
        game: selection || null,
      });
      if (!reply.queued)
        show(
          "No new requests. Matching tests and saved estimates take priority. Failed requests can be retried after a minute.",
        );
      reload((n) => n + 1);
    } catch (e) {
      show((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  if (!feed && !notice) return null;
  const references = feed?.matches ?? [];
  const community = feed?.community ?? [];
  if (
    feed &&
    !feed.enabled &&
    !feed.items.length &&
    !references.length &&
    !community.length &&
    !feed.comparable?.length
  )
    return null;
  const results = new Map(
    feed?.items.filter((r) => r.preset === preset).map((r) => [r.game, r]),
  );
  const matched = references.filter(
    (r) => r.preset === preset && (!selection || selection === r.game),
  );
  const matchedGames = games.filter((g) =>
    matched.some((r) => r.game === g.id),
  );
  const reported = community.filter(
    (r) =>
      r.preset === preset &&
      (!selection || selection === r.game) &&
      !matchedGames.some((g) => g.id === r.game),
  );
  const similar = (feed?.comparable ?? []).filter(
    (r) => r.preset === preset && (!selection || selection === r.game),
  );
  const visible = games.filter(
    (g) =>
      !reported.some((r) => r.game === g.id) &&
      (!selection || selection === g.id) &&
      results.has(g.id) &&
      !matchedGames.includes(g),
  );
  const most = Math.max(
    120,
    ...visible.map((g) => results.get(g.id)?.prediction.high ?? 0),
  );
  const at = (fps: number) => `${(fps / most) * 100}%`;
  const waiting = visible.filter(
    (g) => results.get(g.id)?.state === "queued",
  ).length;
  return (
    <section className="forecast">
      <div className="row">
        <h2>Performance forecast</h2>
        <small>{resolution} · Native</small>
      </div>
      <p>
        {cpu} · {gpu} · {memory}
      </p>
      <p>
        Average FPS at native resolution with ray tracing, upscaling and frame
        generation off. Reviewed tests come first, then ranges built from player
        reports, then AI ranges. AI ranges have low confidence.
      </p>
      <div className="forecastControls">
        <label>
          Game
          <select
            value={selection}
            onChange={(e) => {
              select(Number(e.target.value));
              show("");
            }}
          >
            <option value={0}>All {games.length} games</option>
            {games.map((g) => (
              <option value={g.id} key={g.id}>
                {g.title}
              </option>
            ))}
          </select>
        </label>
        <label>
          Preset
          <select
            value={preset}
            onChange={(e) => {
              change(e.target.value);
              show("");
            }}
          >
            {["Low", "Medium", "High", "Ultra"].map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        </label>
        <button
          className="primary"
          disabled={busy || readOnly || !feed?.enabled}
          onClick={start}
        >
          {busy ? "Queuing…" : selection ? "Estimate FPS" : "Estimate library"}
        </button>
      </div>
      <p className="disclosure">
        Requesting estimates sends the selected titles, CPU, GPU, memory,
        resolution and preset to the configured AI provider, and searches the
        web for the titles and parts. Results are private to this PC version. A
        full library can take around 15 minutes.
      </p>
      <div role="status">
        {notice}
        {waiting > 0 && (
          <p>
            {visible.length - waiting} of {visible.length} processed · You can
            leave this page.
          </p>
        )}
      </div>
      {matchedGames.map((g) => (
        <ReferenceCard
          key={g.id}
          name={g.title}
          refs={matched.filter((r) => r.game === g.id)}
          prior={results.get(g.id)}
        />
      ))}
      {similar.length > 0 && (
        <details className="reference">
          <summary>
            {similar.length} reviewed {similar.length === 1 ? "test" : "tests"}{" "}
            on similar hardware
          </summary>
          <p>
            These share your CPU or GPU. The listed differences can change FPS a
            lot, so they are not used as your estimate.
          </p>
          {similar.map((r) => (
            <p key={[r.source, r.cpu, r.gpu, r.game, r.preset, r.fps].join()}>
              <strong>{games.find((g) => g.id === r.game)?.title}</strong> ·{" "}
              {r.fps} FPS{r.low1 ? ` · 1% low ${r.low1}` : ""} · {r.published}
              <br />
              Different {r.differences?.join(" · ")}
              <br />
              <SourceLink of={r} />
            </p>
          ))}
        </details>
      )}
      {reported.map((r) => (
        <CommunityCard
          key={r.game}
          name={games.find((g) => g.id === r.game)?.title ?? ""}
          row={r}
          ai={results.get(r.game)}
        />
      ))}
      <Totals items={visible.map((g) => results.get(g.id)!)} />
      <div className="board">
        {visible.map((g) => {
          const item = results.get(g.id)!;
          const v = item.prediction;
          return (
            <div className="run" key={g.id}>
              <Cover game={g} />
              <div className="gameInfo">
                <strong>{g.title}</strong>
                {item.previous && (
                  <small>
                    Previous estimate · {item.previous.prediction.low}–
                    {item.previous.prediction.high} FPS ·{" "}
                    {new Date(
                      item.previous.updated * 1000,
                    ).toLocaleDateString()}
                  </small>
                )}
                {item.state === "ready" && v.basis && (
                  <small>{basis[v.basis]}</small>
                )}
                {item.state === "ready" && !!v.sources?.length && (
                  <details>
                    <summary>Web results it used ({v.sources.length})</summary>
                    <p>
                      RigScope checked that each number appears in the result.
                      Settings and hardware can differ from yours.
                    </p>
                    {v.sources.map((x) => (
                      <p key={x.url}>
                        {x.fps} FPS ·{" "}
                        <a
                          href={x.url}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          {x.title || new URL(x.url).hostname} ↗
                        </a>
                      </p>
                    ))}
                  </details>
                )}
                {item.state === "ready" && v.cpu && v.gpu && (
                  <details>
                    <summary>AI estimate · CPU and GPU breakdown</summary>
                    <p>
                      CPU and RAM ceiling: {v.cpu.join("–")} FPS
                      <br />
                      GPU ceiling: {v.gpu.join("–")} FPS
                    </p>
                    <p>
                      The lower ceiling limits the estimate. Overlapping ranges
                      make the bottleneck uncertain. These are model estimates
                      of average FPS, not measured lows.
                    </p>
                    {v.reused?.length && (
                      <p>
                        Reused {v.reused.join(" and ").toUpperCase()} estimates
                        from matching hardware in your history.
                      </p>
                    )}
                  </details>
                )}
                {item.state === "ready" && !v.cpu && (
                  <small>Legacy AI range · request again to update</small>
                )}
                {item.state === "ready" && v.cpu && (
                  <small>
                    {v.limit === "Mixed"
                      ? "Uncertain limit"
                      : "Likely limit · " + v.limit}{" "}
                    · {new Date(item.updated * 1000).toLocaleDateString()}
                  </small>
                )}
              </div>
              {item.state === "ready" && v.low && v.high ? (
                <>
                  <div className="track" aria-hidden="true">
                    <i style={{ left: at(60) }} />
                    <span
                      style={{
                        left: at(v.low),
                        width: `${((v.high - v.low) / most) * 100}%`,
                      }}
                    />
                  </div>
                  <b>
                    {v.low}–{v.high} FPS
                  </b>
                </>
              ) : (
                <span className="note">
                  {item.state === "unknown"
                    ? "No estimate · not out on PC, or no usable data"
                    : item.state === "failed"
                      ? "Unavailable · retry after 1 min"
                      : "Queued"}
                </span>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}

/** Summary of the finished AI ranges, judged by their midpoints. */
function Totals({ items }: { items: Item[] }) {
  const done = items.flatMap(({ prediction: p }) =>
    p.low && p.high ? [{ fps: (p.low + p.high) / 2, limit: p.limit }] : [],
  );
  if (done.length < 3) return null;
  const sorted = done.map((x) => x.fps).sort((a, b) => a - b);
  const median = Math.round(sorted[Math.floor(sorted.length / 2)]);
  const count = (limit: string) => done.filter((x) => x.limit === limit).length;
  return (
    <dl className="stats">
      <div>
        <dt>Typical FPS</dt>
        <dd>{median}</dd>
      </div>
      <div>
        <dt>Games around 60 FPS or more</dt>
        <dd>
          {sorted.filter((x) => x >= 60).length}
          <small> of {done.length}</small>
        </dd>
      </div>
      <div>
        <dt>Held back by the GPU</dt>
        <dd>{count("GPU")}</dd>
      </div>
      <div>
        <dt>Held back by the CPU</dt>
        <dd>{count("CPU")}</dd>
      </div>
    </dl>
  );
}

function CommunityCard({
  name,
  row: r,
  ai,
}: {
  name: string;
  row: Community;
  ai?: Item;
}) {
  const v = ai?.state === "ready" ? ai.prediction : undefined;
  return (
    <div className="line reference">
      <div className="row">
        <strong>{name}</strong>
        <b>
          {r.low}–{r.high} FPS
        </b>
      </div>
      <small>
        Estimate from player reports · around {r.typical} FPS · {r.confidence}{" "}
        confidence ·{" "}
        {r.limit === "Mixed" ? "CPU and GPU balanced" : r.limit + " limited"}
      </small>
      <details>
        <summary>How this was estimated</summary>
        <p>
          About 8 in 10 player reports for comparable PCs fall inside this
          range. Nobody has verified a test of your exact PC.
        </p>
        <ul>
          {r.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
        <p>
          CPU ceiling about {r.cpu_ceiling} FPS ({r.cpu}) · GPU ceiling about{" "}
          {r.gpu_ceiling} FPS ({r.gpu})
        </p>
        <a
          href="https://www.openml.org/d/42737"
          target="_blank"
          rel="noopener noreferrer"
        >
          Peeters et al., OpenML 42737, CC BY ↗
        </a>
      </details>
      {v?.low && v.high && (
        <small>
          AI second opinion · {v.low}–{v.high} FPS
        </small>
      )}
      {ai?.state === "queued" && <small>AI second opinion queued</small>}
    </div>
  );
}

function SourceLink({ of: r }: { of: Reference }) {
  if (!r.source) return <span>Measured by a member, reviewed by an admin</span>;
  return (
    <a href={r.source} target="_blank" rel="noopener noreferrer">
      {new URL(r.source).hostname} ↗
    </a>
  );
}

function ReferenceCard({
  name,
  refs,
  prior,
}: {
  name: string;
  refs: Reference[];
  prior?: Item;
}) {
  const scores = refs.map((r) => r.fps).sort((a, b) => a - b);
  const median =
    (scores[Math.floor((scores.length - 1) / 2)] +
      scores[Math.floor(scores.length / 2)]) /
    2;
  const v = prior?.prediction;
  return (
    <div className="line reference">
      <div className="row">
        <strong>{name}</strong>
        <b>{Number(median.toFixed(1))} FPS</b>
      </div>
      <small>
        Matching hardware ·{" "}
        {refs.length === 1
          ? "One reviewed result"
          : refs.length + " reviewed results · median"}
      </small>
      <details>
        <summary>Test details and sources</summary>
        <p>
          Results apply to the cited tests. Drivers, patches and scenes can
          differ on your PC.
        </p>
        {refs.map((r) => (
          <p key={[r.source, r.fps, r.method].join()}>
            <SourceLink of={r} /> · {r.published} · {r.fps} FPS
            {r.low1 ? ` · 1% low ${r.low1}` : ""}
            {r.low01 ? ` · 0.1% low ${r.low01}` : ""}
            {r.trust === "Questionable" && " · Source needs rechecking"}
            <br />
            {r.cpu} · {r.gpu} · {r.memory} · {r.resolution} · {r.preset}
            <br />
            {r.method}
          </p>
        ))}
        {v?.low && v.high && (
          <p>
            Stored AI estimate {v.low}–{v.high} FPS · midpoint differs from the
            reviewed result by{" "}
            {Math.abs((((v.low + v.high) / 2 - median) / median) * 100).toFixed(
              1,
            )}
            %.
          </p>
        )}
      </details>
    </div>
  );
}

export function BenchmarkAdmin({
  games,
  records,
  request,
  reload,
}: {
  games: Props["games"];
  records: Reviewed[];
  request: (path: string, body: object) => Promise<unknown>;
  reload: () => Promise<void>;
}) {
  const [notice, tell] = useState("");
  const [busy, wait] = useState(false);
  async function act(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    wait(true);
    tell("");
    try {
      await request(
        "admin/benchmarks" + (form.dataset.action ?? ""),
        Object.fromEntries(new FormData(form)),
      );
      form.reset();
      await reload();
      tell(
        form.dataset.action
          ? "Source updated. Review history retained."
          : "Published a matching benchmark.",
      );
    } catch (e) {
      tell((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return (
    <section className="reference">
      <h2>Benchmark sources</h2>
      <p>
        Publish measured averages for global games. Check the hardware, preset,
        test method and source before adding a result. Only matching builds see
        it.
      </p>
      <details>
        <summary>Add a reviewed benchmark</summary>
        <form onSubmit={act}>
          <label>
            Global game
            <select required name="game">
              {games.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.title}
                </option>
              ))}
            </select>
          </label>
          <div className="fields">
            {[
              ["cpu", "CPU", "Intel Core i7-6700"],
              ["gpu", "GPU and VRAM", "RTX 2060 6GB"],
              ["memory", "RAM and channels", "16GB DDR4 · 2×8GB dual-channel"],
              ["resolution", "Resolution", "1920×1080"],
            ].map(([field, label, example]) => (
              <label key={field}>
                {label}
                <input required name={field} placeholder={example} />
              </label>
            ))}
            <label>
              Preset
              <select name="preset" defaultValue="High">
                {["Low", "Medium", "High", "Ultra"].map((p) => (
                  <option key={p}>{p}</option>
                ))}
              </select>
            </label>
            <label>
              Average FPS
              <input
                required
                name="fps"
                type="number"
                min="0.1"
                max="2000"
                step="any"
              />
            </label>
            <label>
              Source URL
              <input required name="source" type="url" placeholder="https://" />
            </label>
            <label>
              Published
              <input name="published" required type="date" />
            </label>
          </div>
          <label>
            Test scene, patch and method
            <input required name="method" maxLength={160} />
          </label>
          <label className="row">
            <input required name="native" type="checkbox" value="confirmed" />I
            verified this measured result at native resolution with RT,
            upscaling and frame generation off.
          </label>
          <button className="primary" disabled={busy}>
            Publish benchmark
          </button>
        </form>
      </details>
      <p role="status">{notice}</p>
      {records.map(({ id, details: r, withdrawn, trust }) => (
        <details key={id}>
          <summary>
            {games.find((g) => g.id === r.game)?.title} · {r.preset} · {r.fps}{" "}
            FPS {withdrawn ? "· Withdrawn" : ""}
            {!withdrawn && trust === "Questionable" ? "· Questionable" : ""}
          </summary>
          <p>
            {r.cpu} · {r.gpu} · {r.memory} · {r.resolution}
          </p>
          <SourceLink of={r} />
          <p>
            {r.published} · {r.method}
          </p>
          {!withdrawn && (
            <form onSubmit={act} data-action={"/" + id + "/withdraw"}>
              <button disabled={busy}>Withdraw from forecasts</button>
            </form>
          )}
          {!withdrawn && (
            <form onSubmit={act} data-action={"/" + id + "/trust"}>
              <input
                type="hidden"
                name="trust"
                value={trust === "Questionable" ? "Verified" : "Questionable"}
              />
              <button disabled={busy}>
                {trust === "Questionable"
                  ? "Mark as verified"
                  : "Flag as questionable"}
              </button>
            </form>
          )}
        </details>
      ))}
    </section>
  );
}
