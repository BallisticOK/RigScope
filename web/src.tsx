import { useState, useEffect, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import {
  CodeXml,
  ArrowUpRight,
  Search,
  Cpu,
  Monitor,
  Gamepad2,
  History,
  Plus,
  User,
  ChartColumn,
  MemoryStick,
  HardDrive,
} from "lucide-react";
import "./style.css";
import { Gpu } from "./Gpu";

const sample = {
  name: "Main Gaming PC",
  cpu: "Intel Core i7-6700",
  gpu: "NVIDIA GeForce RTX 2060 6GB",
  memory: "16GB DDR4 · 2×8GB dual-channel",
  storage: "SSD",
  motherboard: "MSI H110M PRO-VD PLUS",
  resolution: "1920×1080",
  notes: "",
  status: "Current",
};
const suggestions =
  "GTA V Legacy|GTA V Enhanced|FiveM|Rust|Minecraft|Cyberpunk 2077|Red Dead Redemption 2|Fortnite|Marvel Rivals|Spider-Man 2|Helldivers 2|Sons of the Forest|DayZ|Palworld|Watch Dogs 2|Battlefield 2042|Escape from Tarkov|BeamNG.drive|Resident Evil 4 Remake|The Forest|Project Zomboid|7 Days to Die|Subnautica|Subnautica: Below Zero|Far Cry".split(
    "|",
  );
type Snapshot = {
  id: number;
  pc: number;
  spec: typeof sample;
  created: string;
};
type Dashboard = {
  display: string;
  versions: Snapshot[];
  games: { id: number; title: string }[];
  hardware: { model: string; category: string }[];
  results: {
    id: number;
    game: number;
    version: number;
    fps: number;
    preset: string;
    kind: string;
    source: string;
    created: string;
  }[];
};
const logo = (
  <h2 className="logo">
    <svg width="36" height="32" viewBox="0 0 36 32" aria-hidden="true">
      <path
        d="M2 28L14 4M12 28L24 4M22 28L34 4"
        stroke="currentColor"
        strokeWidth="6"
      />
    </svg>
    RigScope
  </h2>
);
const source = (
  <a
    className="source"
    href="https://github.com/BallisticOK/RigScope"
    target="_blank"
    rel="noopener noreferrer"
  >
    <CodeXml size={17} />
    Source on GitHub
    <ArrowUpRight size={15} />
  </a>
);
const tabs = ["Overview", "Game library", "Build history", "Profile"];
const icons = [Monitor, Gamepad2, History, User];
function App() {
  const [filter, filterBy] = useState("All");
  const [query, search] = useState("");
  const [data, set] = useState<Dashboard | null>(),
    [error, warn] = useState(""),
    [tab, go] = useState(0),
    [chosen, choose] = useState(0),
    [modal, open] = useState(""),
    [busy, wait] = useState(false),
    [preset, usePreset] = useState(false),
    [register, signup] = useState(false);
  async function request(path: string, body?: object) {
    const r = await fetch(
      "/api/" + path,
      body
        ? {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-RigScope": "1" },
            body: JSON.stringify(body),
          }
        : {},
    );
    if (r.status === 401) {
      set(null);
      open("");
      choose(0);
      go(0);
      if (path === "dashboard") return null;
    }
    const value = await r.json();
    if (!r.ok) throw Error(value.detail || "Request failed");
    return value;
  }
  useEffect(() => {
    request("dashboard")
      .then(set)
      .catch((e) => warn(e.message));
  }, []);
  const current =
    data?.versions.find((v) => v.id === chosen) ?? data?.versions[0];
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const path = form.dataset.path!;
    const values = Object.fromEntries(new FormData(form));
    wait(true);
    warn("");
    try {
      const response = await request(
        path,
        path === "results" ? { ...values, version: current?.id } : values,
      );
      if (response?.version) {
        choose(response.version);
        go(0);
      }
      if (path.startsWith("logout")) {
        choose(0);
        go(0);
        signup(false);
      }
      set(await request("dashboard"));
      open("");
      usePreset(false);
    } catch (e) {
      warn((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const message = error && <p role="alert">{error}</p>;
  const send = (title: string) => (
    <button className="primary" disabled={busy}>
      {busy ? "Working…" : title}
    </button>
  );
  if (data === undefined)
    return (
      <center>
        {logo}
        {message || "Loading workspace…"}
      </center>
    );
  if (!data)
    return (
      <main className="entry">
        <div className="poster">
          {logo}
          <Gpu />
          <div>
            <small>PC PERFORMANCE JOURNAL</small>
            <h1>
              What changed
              <br />
              since your last build<span>?</span>
            </h1>
            <p>
              Track your hardware upgrades and game benchmarks side by side.
            </p>
          </div>
        </div>
        <section>
          <small>RIGSCOPE / ACCOUNT</small>
          <h1>{register ? "Create account" : "Welcome back"}</h1>
          <form
            data-path={register ? "auth/register" : "auth/login"}
            onSubmit={submit}
          >
            <label>
              Username
              <input
                required
                name="username"
                pattern="[a-zA-Z0-9_\-]{3,32}"
                autoComplete="username"
              />
            </label>
            <label>
              Password
              <input
                required
                type="password"
                name="password"
                minLength={12}
                maxLength={128}
                placeholder="At least 12 characters"
                autoComplete={register ? "new-password" : "current-password"}
              />
            </label>
            {message}
            {send(register ? "Create account" : "Sign in")}
          </form>
          <button
            onClick={() => {
              signup(!register);
              warn("");
            }}
          >
            {register ? "Back to sign in" : "Create account"}
          </button>
          {source}
        </section>
      </main>
    );
  const latest = data.versions.filter(
    (v, i, a) => a.findIndex((x) => x.pc === v.pc) === i,
  );
  const history = data.versions.filter((v) => v.pc === current?.pc);
  const records = data.results.filter((r) => r.version === current?.id);
  const visible = records.filter((r) => filter === "All" || r.kind === filter);
  const scale = records.reduce((best, r) => Math.max(best, r.fps), 1);
  const spec = current?.spec;
  const initial = modal === "Upgrade PC" ? spec : preset ? sample : null;
  const add = (name: string) => (
    <button
      className="primary"
      onClick={() => {
        warn("");
        open(name);
      }}
    >
      <Plus size={17} />
      {name}
    </button>
  );
  return (
    <div className="layout">
      <aside>
        {logo}
        <nav>
          {tabs.map((t, i) => {
            const Icon = icons[i];
            return (
              <button
                key={t}
                className={i === tab ? "active" : ""}
                onClick={() => {
                  go(i);
                  warn("");
                }}
              >
                <Icon size={18} />
                {t}
              </button>
            );
          })}
        </nav>
        {add("Add PC")}
      </aside>
      <main>
        <header>
          {source}
          <select
            aria-label="Selected PC"
            value={current?.pc ?? ""}
            onChange={(e) =>
              choose(latest.find((v) => v.pc === Number(e.target.value))!.id)
            }
          >
            {!current && <option>No PCs yet</option>}
            {latest.map((v) => (
              <option key={v.pc} value={v.pc}>
                {v.spec.name}
              </option>
            ))}
          </select>
          <button onClick={() => go(3)}>
            <User size={16} />
            {data.display}
          </button>
        </header>
        <article>
          <small>
            {latest.length} PCs　/　{data.games.length} games　/　
            {data.results.length} results
          </small>
          <h1>{tabs[tab]}</h1>
          {!modal && message}
          {tab === 0 &&
            (!spec ? (
              <section className="hero">
                <Gpu />
                <h2>Start with your PC</h2>
                <p>
                  Save your current hardware to track upgrades and compare game
                  performance.
                </p>
                {add("Add PC")}
              </section>
            ) : (
              <>
                <section className="hero">
                  <Gpu />
                  <small>
                    {spec.status} · Version{" "}
                    {history.length - history.indexOf(current)} /{" "}
                    {history.length}
                  </small>
                  <h2>{spec.name}</h2>
                  <p>
                    {spec.resolution} · {spec.motherboard}
                  </p>
                  {current === history[0] ? (
                    add("Upgrade PC")
                  ) : (
                    <button onClick={() => choose(history[0].id)}>
                      Return to latest
                    </button>
                  )}
                </section>
                <div className="grid">
                  {[
                    ["CPU", spec.cpu],
                    ["GPU", spec.gpu],
                    ["Memory", spec.memory],
                    ["Storage", spec.storage],
                  ].map(([label, value], i) => {
                    const Icon = [Cpu, Monitor, MemoryStick, HardDrive][i];
                    return (
                      <section key={label}>
                        <Icon />
                        <p>{label}</p>
                        {value}
                      </section>
                    );
                  })}
                </div>
                {spec.notes && <p>{spec.notes}</p>}
                <section>
                  <div className="row">
                    <h2>
                      <ChartColumn />
                      Performance
                    </h2>
                    {data.games.length ? add("Log result") : add("Add game")}
                  </div>
                  {!records.length && (
                    <p>
                      No results for this configuration.{" "}
                      {data.games.length
                        ? "Log a sourced estimate or a reported measurement."
                        : "Add a game to start tracking FPS."}
                    </p>
                  )}
                  {!!records.length && (
                    <div className="filters">
                      {["All", "Estimate", "Reported measurement"].map((f) => (
                        <button
                          key={f}
                          aria-pressed={filter === f}
                          onClick={() => filterBy(f)}
                        >
                          {f} (
                          {
                            records.filter((r) => f === "All" || r.kind === f)
                              .length
                          }
                          )
                        </button>
                      ))}
                    </div>
                  )}
                  {visible.map((r) => (
                    <div className="line" key={r.id}>
                      <div className="row">
                        <strong>
                          {data.games.find((g) => g.id === r.game)?.title}
                        </strong>
                        <b>{r.fps} FPS</b>
                      </div>
                      <meter min={0} max={scale} value={r.fps} />
                      <p>
                        {r.kind} · {r.preset} · {r.source} ·{" "}
                        {r.created.slice(0, 10)}
                      </p>
                    </div>
                  ))}
                </section>
              </>
            ))}
          {tab === 1 && (
            <section>
              <div className="row">
                {data.games.length} games{add("Add game")}
              </div>
              <label className="search">
                <Search size={17} />
                <input
                  aria-label="Search games"
                  placeholder="Search games"
                  value={query}
                  onChange={(e) => search(e.target.value)}
                />
              </label>
              {data.games
                .filter((g) =>
                  g.title.toLowerCase().includes(query.trim().toLowerCase()),
                )
                .map((g) => (
                  <div className="line row" key={g.id}>
                    {g.title}
                    <small>
                      {data.results.filter((r) => r.game === g.id).length}{" "}
                      results
                    </small>
                  </div>
                ))}
            </section>
          )}
          {tab === 2 && (
            <section>
              {!current && "Add a PC to begin."}
              {history.map((v, i) => (
                <button
                  key={v.id}
                  onClick={() => {
                    choose(v.id);
                    go(0);
                  }}
                >
                  V{history.length - i} · {v.created.slice(0, 10)} ·{" "}
                  {v.spec.name} · {v.spec.gpu}
                </button>
              ))}
            </section>
          )}
          {tab === 3 && (
            <section>
              <form data-path="profile" onSubmit={submit}>
                <label>
                  Display name
                  <input name="display" defaultValue={data.display} required />
                </label>
                {send("Save profile")}
              </form>
              {["logout", "logout?everywhere=true"].map((path, i) => (
                <form key={path} data-path={path} onSubmit={submit}>
                  <button>{i ? "Sign out everywhere" : "Sign out"}</button>
                </form>
              ))}
            </section>
          )}
        </article>
      </main>
      {modal && (
        <dialog
          ref={(d) => {
            if (d && !d.open) d.showModal();
          }}
          onCancel={() => {
            open("");
            warn("");
            usePreset(false);
          }}
        >
          <div className="row">
            <h2>{modal}</h2>
            <button
              onClick={() => {
                open("");
                warn("");
                usePreset(false);
              }}
            >
              Cancel
            </button>
          </div>
          <form
            data-path={
              modal === "Add game"
                ? "games"
                : modal === "Log result"
                  ? "results"
                  : modal === "Upgrade PC"
                    ? "pcs?pc=" + current!.pc
                    : "pcs"
            }
            onSubmit={submit}
          >
            {modal === "Add game" ? (
              <label>
                Game title
                <input list="titles" required name="title" />
                <datalist id="titles">
                  {suggestions.map((t) => (
                    <option key={t}>{t}</option>
                  ))}
                </datalist>
              </label>
            ) : modal === "Log result" ? (
              <>
                <label>
                  Game
                  <select name="game">
                    {data.games.map((g) => (
                      <option key={g.id} value={g.id}>
                        {g.title}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Record type
                  <select name="kind">
                    <option>Estimate</option>
                    <option>Reported measurement</option>
                  </select>
                </label>
                <label>
                  Average FPS
                  <input
                    name="fps"
                    type="number"
                    min=".01"
                    step=".01"
                    required
                  />
                </label>
                <label>
                  Graphics preset
                  <input name="preset" required />
                </label>
                <label>
                  Source or test method
                  <input name="source" required />
                </label>
              </>
            ) : (
              <>
                {modal === "Add PC" && (
                  <button type="button" onClick={() => usePreset(true)}>
                    Use Main Gaming PC preset
                  </button>
                )}
                <div className="fields" key={String(preset)}>
                  {(Object.keys(sample) as (keyof typeof sample)[]).map((k) => (
                    <label key={k}>
                      {k === "cpu" || k === "gpu" ? k.toUpperCase() : k}
                      {k === "status" ? (
                        <select name={k} defaultValue={initial?.status}>
                          {["Current", "Planned", "Previous", "Archived"].map(
                            (x) => (
                              <option key={x}>{x}</option>
                            ),
                          )}
                        </select>
                      ) : (
                        <>
                          <input
                            name={k}
                            list={k}
                            defaultValue={initial?.[k]}
                            required={k !== "notes"}
                          />
                          <datalist id={k}>
                            {data.hardware
                              .filter((h) => h.category === k)
                              .map((h) => (
                                <option key={h.model}>{h.model}</option>
                              ))}
                          </datalist>
                        </>
                      )}
                    </label>
                  ))}
                </div>
              </>
            )}
            {message}
            {send("Save")}
          </form>
        </dialog>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
