import { useEffect, useState } from "react";

type Row = {
  id: number;
  title: string;
  fps: number;
  preset: string;
  state: string;
};
const states: Record<string, string> = {
  pending: "Waiting for review",
  approved: "Published for matching PCs",
  rejected: "Not published",
};

export function Submissions({
  version,
  games,
  request,
  reload,
}: {
  version: number;
  games: { id: number; title: string }[];
  request: (path: string, body?: object) => Promise<any>;
  reload: () => Promise<void>;
}) {
  const [list, set] = useState<Row[]>([]);
  const [notice, tell] = useState("");
  const [busy, wait] = useState(false);
  const load = async () => set((await request("submissions")) ?? []);
  useEffect(() => {
    load().catch(() => {});
  }, []);
  if (!games.length) return null;
  const number = (name: string, label: string, required = false) => (
    <label>
      {label}
      <input
        name={name}
        type="number"
        min="0.1"
        max="2000"
        step="any"
        required={required}
      />
    </label>
  );
  return (
    <section className="stack reference">
      <details>
        <summary>Share a measured FPS result</summary>
        <p>
          Measured FPS on this PC? An admin reviews it, then everyone with the
          same hardware sees it instead of a guess. Your name is not shown. It
          is also saved to your own results.
        </p>
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const form = e.currentTarget;
            const body = Object.fromEntries(
              [...new FormData(form)].filter(([, v]) => v !== ""),
            );
            wait(true);
            tell("");
            try {
              await request("submissions", { ...body, version });
              form.reset();
              tell("Sent for review and saved to your results.");
              await Promise.all([load(), reload()]);
            } catch (error) {
              tell((error as Error).message);
            } finally {
              wait(false);
            }
          }}
        >
          <div className="fields">
            <label>
              Game played
              <select name="game">
                {games.map((g) => (
                  <option key={g.id} value={g.id}>
                    {g.title}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Quality preset
              <select name="preset" defaultValue="High">
                {["Low", "Medium", "High", "Ultra"].map((p) => (
                  <option key={p}>{p}</option>
                ))}
              </select>
            </label>
            {number("fps", "Measured average", true)}
            {number("low1", "1% low (optional)")}
            {number("low01", "0.1% low (optional)")}
            <label>
              Length in seconds
              <input
                name="seconds"
                type="number"
                min={30}
                max={7200}
                defaultValue={60}
                required
              />
            </label>
            <label>
              Measuring tool
              <input
                name="tool"
                required
                maxLength={60}
                placeholder="CapFrameX, MSI Afterburner"
              />
            </label>
            <label>
              Scene or benchmark
              <input
                name="scene"
                required
                maxLength={80}
                placeholder="Built-in benchmark"
              />
            </label>
            <label>
              Game version (optional)
              <input name="game_version" maxLength={80} />
            </label>
          </div>
          <label className="row">
            <input name="native" type="checkbox" value="confirmed" required />
            Native resolution, with ray tracing, upscaling and frame generation
            off
          </label>
          <label className="row">
            <input name="genuine" type="checkbox" value="confirmed" required />I
            measured this on this PC
          </label>
          <button className="primary" disabled={busy}>
            Send for review
          </button>
        </form>
        {notice && <p role="status">{notice}</p>}
        {list.map((r) => (
          <p key={r.id}>
            <strong>{r.title}</strong> · {r.preset} · {r.fps} FPS ·{" "}
            {states[r.state]}
          </p>
        ))}
      </details>
    </section>
  );
}
