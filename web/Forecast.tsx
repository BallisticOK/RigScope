import { useState, useEffect } from "react";
import { Gauge } from "lucide-react";

type Item = {
  game: number;
  preset: string;
  state: "queued" | "ready" | "failed" | "unknown";
  updated: number;
  prediction: { low?: number; high?: number; limit?: string };
};
type Feed = { enabled: boolean; items: Item[] };
type Props = {
  version: number;
  resolution: string;
  games: { id: number; title: string }[];
  request: (path: string, body?: object) => Promise<Feed & { queued: number }>;
};

export function Forecast({ version, resolution, games, request }: Props) {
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
          "No new requests. Saved estimates are reused. Failed requests can be retried after a minute.",
        );
      reload((n) => n + 1);
    } catch (e) {
      show((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  if (!feed && !notice) return null;
  if (feed && !feed.enabled && !feed.items.length) return null;
  const results = new Map(
    feed?.items.filter((r) => r.preset === preset).map((r) => [r.game, r]),
  );
  const visible = games.filter(
    (g) => (!selection || selection === g.id) && results.has(g.id),
  );
  const waiting = visible.filter(
    (g) => results.get(g.id)?.state === "queued",
  ).length;
  return (
    <section className="forecast">
      <div className="row">
        <h2>
          <Gauge />
          AI performance estimates
        </h2>
        <small>{resolution} · Native</small>
      </div>
      <p>
        Estimated average FPS with ray tracing, upscaling and frame generation
        off. Low confidence · AI predictions without verified benchmark sources.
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
          disabled={busy || !feed?.enabled}
          onClick={start}
        >
          {busy ? "Queuing…" : selection ? "Estimate FPS" : "Estimate library"}
        </button>
      </div>
      <p className="disclosure">
        Requesting estimates sends the selected titles, CPU, GPU, memory,
        resolution and preset to the configured AI provider. Results are private
        to this PC version.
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
      <div className="forecastList">
        {visible.map((g) => {
          const item = results.get(g.id)!;
          const v = item.prediction;
          return (
            <div className="line row" key={g.id}>
              <div className="gameInfo">
                <strong>{g.title}</strong>
                {item.state === "ready" && (
                  <small>
                    {v.limit === "Mixed"
                      ? "Mixed limits"
                      : "Likely limit · " + v.limit}{" "}
                    · {new Date(item.updated * 1000).toLocaleDateString()}
                  </small>
                )}
              </div>
              {item.state === "ready" ? (
                <b>
                  {v.low}–{v.high} FPS
                </b>
              ) : (
                <span>
                  {item.state === "unknown"
                    ? "Insufficient benchmark data"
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
