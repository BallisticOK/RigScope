import { useEffect, useState } from "react";
import { MonitorDown } from "lucide-react";

export type Parts = Record<string, string | number>;
type Device = {
  id: number;
  pc: number;
  name: string;
  agent: string;
  created: number;
  seen: number;
  changes: Record<string, [string, string]>;
};
type Props = {
  builds: { pc: number; name: string }[];
  request: (path: string, body?: object) => Promise<any>;
  reload: () => Promise<void>;
};
const download =
  "https://github.com/BallisticOK/RigScope/releases/latest/download/RigScope-Companion.exe";

/** Optional details of a PC. Keys match portability.Parts. */
export const fields: [string, string, string, string?][] = [
  ["cpu_cores", "CPU cores", "number"],
  ["cpu_threads", "CPU threads", "number"],
  ["cpu_mhz", "CPU base clock (MHz)", "number", " MHz"],
  ["vram_gb", "VRAM (GB)", "number", " GB"],
  ["gpu_driver", "GPU driver", "text"],
  ["other_gpus", "Other GPUs", "text"],
  ["ram_gb", "RAM total (GB)", "number", " GB"],
  ["ram_type", "RAM type", "text"],
  ["ram_modules", "RAM modules", "number"],
  ["ram_channels", "RAM channels", "number"],
  ["ram_mhz", "RAM speed (MT/s)", "number", " MT/s"],
  ["ram_timings", "RAM timings", "text"],
  ["drives", "Drives", "text"],
  ["refresh_hz", "Refresh rate (Hz)", "number", " Hz"],
  ["os", "Operating system", "text"],
  ["bios", "BIOS version", "text"],
  ["cooling", "Cooling", "text"],
  ["psu", "Power supply", "text"],
  ["case", "Case", "text"],
];

export function PartInputs({ parts }: { parts?: Parts }) {
  return (
    <details>
      <summary>More details (optional)</summary>
      <div className="fields">
        <label>
          Form factor
          <select name="parts.form" defaultValue={parts?.form ?? ""}>
            <option value="">Not set</option>
            {["Desktop", "Laptop", "Server", "Handheld"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        {fields.map(([key, label, type]) => (
          <label key={key}>
            {label}
            <input
              name={"parts." + key}
              type={type}
              step={type === "number" ? "any" : undefined}
              min={type === "number" ? 1 : undefined}
              maxLength={key === "drives" ? 400 : 160}
              defaultValue={parts?.[key]}
            />
          </label>
        ))}
      </div>
    </details>
  );
}

/** Gather "parts.*" inputs into one object and leave out empty ones. */
export function nestParts(values: Record<string, unknown>) {
  const parts: Record<string, unknown> = {};
  const rest: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(values))
    if (!k.startsWith("parts.")) rest[k] = v;
    else if (v !== "") parts[k.slice(6)] = v;
  return { ...rest, parts };
}

export function PartList({ parts }: { parts?: Parts }) {
  const known = fields.filter(([key]) => parts?.[key]);
  if (!parts || (!known.length && !parts.form)) return null;
  return (
    <section>
      <details>
        <summary>Full specifications</summary>
        <table>
          <tbody>
            {parts.form && (
              <tr>
                <th>Form factor</th>
                <td>{parts.form}</td>
              </tr>
            )}
            {known.map(([key, label, , unit = ""]) => (
              <tr key={key}>
                <th>{label.replace(/ \((MHz|GB|MT\/s|Hz)\)/, "")}</th>
                <td>
                  {parts[key]}
                  {unit}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}

export function Devices({ builds, request, reload }: Props) {
  const [list, set] = useState<Device[]>([]);
  const [link, reveal] = useState("");
  const [pairing, begin] = useState(false);
  const [notice, tell] = useState("");
  const [busy, wait] = useState(false);
  const load = async () => {
    const rows: Device[] = (await request("devices")) ?? [];
    set(rows);
    return rows;
  };
  useEffect(() => {
    load().catch((e) => tell(e.message));
  }, []);
  // While a link is waiting, watch for the app so the new PC simply appears.
  useEffect(() => {
    if (!pairing) return;
    const before = new Set(list.map((d) => d.id));
    let closed = false;
    const timer = window.setInterval(async () => {
      try {
        const added = (await load()).find((d) => !before.has(d.id));
        if (!added || closed) return;
        reveal("");
        begin(false);
        tell(`${added.name} is connected. Its specs are saved.`);
        await reload();
      } catch {
        // The next check tries again.
      }
    }, 3000);
    const stop = window.setTimeout(() => {
      reveal("");
      begin(false);
      tell("That link expired. Create a new one when you are ready.");
    }, 15 * 60000);
    return () => {
      closed = true;
      window.clearInterval(timer);
      window.clearTimeout(stop);
    };
  }, [pairing]);
  async function run(work: () => Promise<void>) {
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
  const act = (d: Device, action: string, done: string) =>
    run(async () => {
      await request(`devices/${d.id}/${action}`, {});
      await Promise.all([load(), reload()]);
      tell(done);
    });
  return (
    <section className="stack">
      <h2>
        <MonitorDown />
        Connect this PC
      </h2>
      <p>
        The Windows companion app fills in your specs. It reads hardware models
        only, shows them to you first, and sends nothing until you press the
        button.
      </p>
      <ol>
        <li>
          <a href={download}>Download RigScope Companion for Windows</a>. It is
          not code-signed yet, so Windows may ask you to confirm.
        </li>
        <li>Create a link below and copy it.</li>
        <li>Open the app, paste the link and send your specs.</li>
      </ol>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const pc = Number(new FormData(e.currentTarget).get("target"));
          run(async () => {
            const { code } = await request("devices/pair", pc ? { pc } : {});
            reveal(`${location.origin}/#pair=${code}`);
            begin(true);
          });
        }}
      >
        <label>
          Save specs to
          <select name="target">
            <option value={0}>A new PC</option>
            {builds.map((b) => (
              <option key={b.pc} value={b.pc}>
                {b.name} (adds a new version)
              </option>
            ))}
          </select>
        </label>
        <button className="primary" disabled={busy}>
          Create connection link
        </button>
      </form>
      {link && (
        <div className="recovery">
          <p>
            Works once, for 15 minutes. Anyone with this link can add a PC to
            your account, so do not share it.
          </p>
          <code>{link}</code>
          <button
            type="button"
            onClick={() =>
              navigator.clipboard
                .writeText(link)
                .then(() => tell("Copied. Paste it into the app."))
                .catch(() => tell("Select the link and copy it."))
            }
          >
            Copy link
          </button>
        </div>
      )}
      {pairing && <p>Waiting for the app…</p>}
      {notice && <p role="status">{notice}</p>}
      {list.map((d) => {
        const changes = Object.entries(d.changes);
        return (
          <div className="line" key={d.id}>
            <div className="row">
              <div className="gameInfo">
                <strong>{d.name}</strong>
                <small>
                  App {d.agent} · Last seen{" "}
                  {new Date(d.seen * 1000).toLocaleString()}
                </small>
              </div>
              <button
                disabled={busy}
                onClick={() =>
                  act(d, "remove", "Device removed. Its PC is still saved.")
                }
              >
                Remove device
              </button>
            </div>
            {changes.length > 0 && (
              <>
                <p>
                  <strong>New hardware found.</strong> Is this an upgrade?
                </p>
                {changes.map(([k, [a, b]]) => (
                  <p key={k}>
                    {k.toUpperCase()}: {a} → {b}
                  </p>
                ))}
                <div className="filters">
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() => act(d, "upgrade", "Upgrade saved.")}
                  >
                    Yes, save as an upgrade
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => act(d, "replace", "New PC saved.")}
                  >
                    No, it is a different PC
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => act(d, "dismiss", "Change ignored.")}
                  >
                    Ignore
                  </button>
                </div>
              </>
            )}
          </div>
        );
      })}
    </section>
  );
}
