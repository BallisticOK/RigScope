import { lazy, Suspense, useState, useEffect, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import {
  ShieldCheck,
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
import { Forecast, BenchmarkAdmin, type Reviewed } from "./Forecast";
import { Gpu } from "./Gpu";
import { SearchPage } from "./Search";
import { Submissions } from "./Submissions";
import {
  Devices,
  nestParts,
  PartInputs,
  PartList,
  type Parts,
} from "./Devices";
import {
  GameAdmin,
  GameDetail,
  ResearchAdmin,
  type GameDetails,
} from "./Research";

// Charts load on first use so sign-in stays light.
const Analytics = lazy(() =>
  import("./Analytics").then((m) => ({ default: m.Analytics })),
);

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
  spec: typeof sample & { parts?: Parts };
  created: string;
  shared?: { owner: string; level: "view" | "edit"; id: number };
};
type Game = {
  id: number;
  title: string;
  url: string;
  category: string;
  status: "global" | "pending" | "private";
  store_id?: string | null;
  details?: GameDetails;
};
function GameInfo({ game: g }: { game: Game }) {
  return (
    <div className="gameInfo">
      <strong>
        {g.url ? (
          <a href={g.url} target="_blank" rel="noopener noreferrer">
            {g.title} <ArrowUpRight size={14} />
          </a>
        ) : (
          g.title
        )}
      </strong>
      <small>
        {g.status === "global"
          ? "Global"
          : g.status === "pending"
            ? "Private · awaiting review"
            : "Private"}
        {g.category && " · " + g.category}
      </small>
      <GameDetail game={g} />
    </div>
  );
}
function HardwareInput({
  name,
  value,
  starters,
  request,
}: {
  name: string;
  value?: string;
  starters: string[];
  request: (path: string) => Promise<{ model: string }[]>;
}) {
  const [found, show] = useState<string[]>(starters);
  const [text, type] = useState("");
  const searchable = name === "cpu" || name === "gpu";
  useEffect(() => {
    if (!searchable || text.trim().length < 2) return;
    let closed = false;
    const timer = window.setTimeout(() => {
      request(`hardware?kind=${name}&q=${encodeURIComponent(text)}`)
        .then((rows) => !closed && show(rows.map((r) => r.model)))
        .catch(() => {});
    }, 200);
    return () => {
      closed = true;
      window.clearTimeout(timer);
    };
  }, [text]);
  return (
    <>
      <input
        name={name}
        list={name}
        defaultValue={value}
        required={name !== "notes"}
        maxLength={name === "notes" ? 2000 : 160}
        autoComplete="off"
        placeholder={searchable ? "Type a model, or enter your own" : undefined}
        onChange={(e) => type(e.target.value)}
      />
      <datalist id={name}>
        {found.map((m) => (
          <option key={m}>{m}</option>
        ))}
      </datalist>
    </>
  );
}
function DataTools({
  request,
  reload,
}: {
  request: (path: string, body?: object) => Promise<{ added: number }>;
  reload: () => Promise<void>;
}) {
  const [notice, tell] = useState("");
  return (
    <section>
      <h2>Your data</h2>
      <p>
        Exports contain your PCs, results and estimates. Importing adds the PCs
        from an export as new entries and leaves existing ones alone.
      </p>
      <div className="filters">
        <a className="button" href="/api/export.json" download>
          Export everything (JSON)
        </a>
        <a className="button" href="/api/export.csv" download>
          Export results (CSV)
        </a>
      </div>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          const form = e.currentTarget;
          tell("");
          try {
            const file = new FormData(form).get("file") as File;
            const { pcs } = JSON.parse(await file.text());
            const { added } = await request("import", { pcs });
            tell(`${added} ${added === 1 ? "PC" : "PCs"} imported.`);
            form.reset();
            await reload();
          } catch (error) {
            tell(
              error instanceof SyntaxError
                ? "That file is not a RigScope JSON export."
                : (error as Error).message,
            );
          }
        }}
      >
        <label>
          Import PCs from a JSON export
          <input
            type="file"
            name="file"
            accept="application/json,.json"
            required
          />
        </label>
        <button>Import PCs</button>
      </form>
      {notice && <p role="status">{notice}</p>}
    </section>
  );
}
type Access = { id: number; username: string; level: "view" | "edit" };
function Sharing({
  build,
  request,
  reload,
}: {
  build: Snapshot;
  request: (path: string, body?: object) => Promise<any>;
  reload: () => Promise<void>;
}) {
  const [list, set] = useState<Access[]>([]);
  const [notice, tell] = useState("");
  const [busy, wait] = useState(false);
  const path = `pcs/${build.pc}/shares`;
  useEffect(() => {
    if (!build.shared)
      request(path)
        .then((rows) => set(rows ?? []))
        .catch((e) => tell(e.message));
  }, [build.pc]);
  async function act(target: string, body: object, done: string) {
    wait(true);
    tell("");
    try {
      await request(target, body);
      if (build.shared) await reload();
      else set(await request(path));
      tell(done);
    } catch (e) {
      tell((e as Error).message);
    } finally {
      wait(false);
    }
  }
  if (build.shared)
    return (
      <section>
        <div className="row">
          <p>
            Shared by {build.shared.owner} ·{" "}
            {build.shared.level === "edit"
              ? "You can add results and request estimates"
              : "View only"}
          </p>
          <button
            disabled={busy}
            onClick={() =>
              act(`shares/${build.shared!.id}/remove`, {}, "Removed.")
            }
          >
            Leave shared PC
          </button>
        </div>
        {notice && <p role="alert">{notice}</p>}
      </section>
    );
  return (
    <section className="stack">
      <details>
        <summary>Share this PC ({list.length})</summary>
        <p>
          Shared accounts see every version, its results and estimates. Your
          notes and private games stay hidden.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const form = e.currentTarget;
            act(path, Object.fromEntries(new FormData(form)), "Access saved.");
            form.reset();
          }}
        >
          <div className="fields">
            <label>
              Share with username
              <input
                name="username"
                required
                pattern="[a-zA-Z0-9_\\-]{3,32}"
                autoComplete="off"
              />
            </label>
            <label>
              Access
              <select name="level">
                <option value="view">View only</option>
                <option value="edit">Add results and estimates</option>
              </select>
            </label>
          </div>
          <button className="primary" disabled={busy}>
            Share PC
          </button>
        </form>
        {notice && <p role="status">{notice}</p>}
        {list.map((a) => (
          <div className="row line" key={a.id}>
            <strong>{a.username}</strong>
            <small>
              {a.level === "edit" ? "Can add results" : "View only"}
            </small>
            <button
              disabled={busy}
              onClick={() =>
                act(`shares/${a.id}/remove`, {}, "Access removed.")
              }
            >
              Remove access
            </button>
          </div>
        ))}
      </details>
    </section>
  );
}
type Member = {
  id: number;
  username: string;
  admin: boolean;
  suspended: boolean;
  self: boolean;
};
type Dashboard = {
  members: Member[];
  audit: {
    id: number;
    username: string;
    event: string;
    target: number;
    created: number;
  }[];
  benchmarks: Reviewed[];
  mfa: boolean;
  mfaAvailable: boolean;
  sessions: { id: number; device: string; expires: number; current: boolean }[];
  recoveryUntil: number | null;
  admin: boolean;
  pending: Game[];
  display: string;
  versions: Snapshot[];
  games: Game[];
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
const tabs = [
  "Overview",
  "Game library",
  "Build history",
  "Profile",
  "Admin",
  "Analytics",
  "Search",
];
const icons = [Monitor, Gamepad2, History, User, ShieldCheck, ChartColumn];
// Navigation order. Search opens from the header. Admin only appears for administrators.
const order = [0, 5, 1, 2, 3, 4];
function NewPassword() {
  return (
    <>
      <label>
        New password
        <input
          required
          name="password"
          type="password"
          autoComplete="new-password"
          minLength={12}
          maxLength={128}
          placeholder="At least 12 characters"
        />
      </label>
      <label>
        Confirm new password
        <input
          required
          name="confirm"
          type="password"
          autoComplete="new-password"
          minLength={12}
          maxLength={128}
        />
      </label>
    </>
  );
}
function FactorField() {
  return (
    <label>
      Authenticator or backup code
      <input
        name="factor"
        type="password"
        autoComplete="one-time-code"
        required
        maxLength={80}
        placeholder="Use a fresh code"
      />
    </label>
  );
}

type Setup = { qr: string; secret: string; ticket: string };
type SecurityRequest = (
  path: string,
  body: object,
) => Promise<{ code?: string; backups?: string[] } & Partial<Setup>>;

function Authenticator({
  data,
  request,
  reload,
}: {
  data: Dashboard;
  request: SecurityRequest;
  reload: () => Promise<void>;
}) {
  const [setup, stage] = useState<Setup>();
  const [codes, showCodes] = useState<string[]>([]);
  const [operation, choose] = useState("");
  const [busy, wait] = useState(false);
  const [error, warn] = useState("");
  const action = setup ? "confirm" : data.mfa ? operation : "start";
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const args = Object.fromEntries(new FormData(form));
    wait(true);
    warn("");
    try {
      const reply = await request(
        "account/mfa/" + action,
        setup ? { ...args, ticket: setup.ticket } : args,
      );
      form.reset();
      if (reply.ticket && reply.secret && reply.qr) {
        stage({ ticket: reply.ticket, secret: reply.secret, qr: reply.qr });
        return;
      }
      stage(undefined);
      choose("");
      showCodes(reply.backups ?? []);
      await reload();
    } catch (e) {
      warn((e as Error).message);
    } finally {
      wait(false);
    }
  }
  if (!data.mfaAvailable && !data.mfa) return null;
  const cancel = () => {
    stage(undefined);
    choose("");
    warn("");
  };
  return (
    <section className="authenticator">
      <div className="row">
        <h2>Two-factor authentication</h2>
        <small>{data.mfa ? "Enabled" : "Off"}</small>
      </div>
      {error && <p role="alert">{error}</p>}
      {codes.length > 0 ? (
        <div className="recovery">
          <h3>Save your eight backup codes</h3>
          <p>
            Each replaces one authenticator code. Keep them offline, separate
            from your password recovery code. You will only see them once.
          </p>
          <div className="backupCodes">
            {codes.map((c) => (
              <code key={c}>{c}</code>
            ))}
          </div>
          <button onClick={() => showCodes([])}>I saved my backup codes</button>
        </div>
      ) : data.mfa && !operation ? (
        <>
          <p>
            Use your authenticator app at sign-in. Replacing codes invalidates
            all previous backups.
          </p>
          <div className="row">
            <button onClick={() => choose("replace")}>
              Replace backup codes
            </button>
            <button onClick={() => choose("disable")}>
              Disable two-factor authentication
            </button>
          </div>
        </>
      ) : (
        <form key={action} onSubmit={submit}>
          {setup ? (
            <>
              <p>
                Scan with an authenticator app or enter this key manually.
                Confirm within 10 minutes.
              </p>
              <img
                width="220"
                src={setup.qr}
                alt="Authenticator setup QR code"
              />
              <code>{setup.secret}</code>
              <label>
                Six-digit code
                <input
                  name="factor"
                  required
                  inputMode="numeric"
                  pattern="[0-9]{6}"
                  autoComplete="one-time-code"
                />
              </label>
            </>
          ) : (
            <>
              {!data.mfa && (
                <p>
                  Use a time-based code from your authenticator app when signing
                  in or resetting your password.
                </p>
              )}
              <label>
                Password for two-factor settings
                <input
                  type="password"
                  name="current"
                  required
                  autoComplete="current-password"
                  maxLength={128}
                />
              </label>
              {data.mfa && <FactorField />}
            </>
          )}
          <p>
            {action === "disable"
              ? "Disabling removes your second factor and all backup codes. "
              : ""}
            Completing this change signs out other sessions.
          </p>
          <div className="row">
            <button className="primary" disabled={busy}>
              {action === "start"
                ? "Set up authenticator"
                : action === "confirm"
                  ? "Enable two-factor authentication"
                  : action === "disable"
                    ? "Confirm disable"
                    : "Generate new backup codes"}
            </button>
            {action !== "start" && (
              <button type="button" disabled={busy} onClick={cancel}>
                Cancel
              </button>
            )}
          </div>
        </form>
      )}
    </section>
  );
}

function AccountSecurity({
  data,
  request,
  reload,
}: {
  data: Dashboard;
  request: SecurityRequest;
  reload: () => Promise<void>;
}) {
  const [code, reveal] = useState("");
  const [notice, tell] = useState("");
  const [saving, save] = useState(false);
  const active = data.recoveryUntil && data.recoveryUntil > Date.now() / 1000;
  const current = (
    <label>
      Current password
      <input
        type="password"
        required
        name="current"
        autoComplete="current-password"
        maxLength={128}
      />
    </label>
  );
  async function update(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const path = form.dataset.path!;
    const body = Object.fromEntries(new FormData(form));
    if (body.password !== body.confirm) {
      tell("New passwords must match.");
      return;
    }
    delete body.confirm;
    save(true);
    tell("");
    try {
      const reply = await request(path, body);
      form.reset();
      if (path.startsWith("account/")) reveal(reply.code ?? "");
      tell(
        reply.code
          ? "Recovery code generated. Save it below."
          : path === "account/password"
            ? "Password changed. Other sessions and recovery codes have been revoked."
            : "Session signed out.",
      );
      await reload();
    } catch (e) {
      tell((e as Error).message);
    } finally {
      save(false);
    }
  }
  return (
    <div className="security">
      <Authenticator data={data} request={request} reload={reload} />
      {notice && (
        <p className="securityNotice" role="status">
          {notice}
        </p>
      )}
      <section>
        <h2>Change password</h2>
        <p>
          Changing your password signs out other sessions and invalidates your
          recovery code.
        </p>
        <form data-path="account/password" onSubmit={update}>
          {current}
          {data.mfa && <FactorField />}
          <NewPassword />
          <button className="primary" disabled={saving}>
            Change password
          </button>
        </form>
      </section>
      <section>
        <h2>Account recovery</h2>
        <p>
          Save a single-use code offline to reset a forgotten password. It
          expires in 90 days. Generating another code replaces the old one.
        </p>
        {active && (
          <small>
            Code expires{" "}
            {new Date(data.recoveryUntil! * 1000).toLocaleDateString()}
          </small>
        )}
        {code ? (
          <div className="recovery">
            <p>
              Save this code now. It will disappear when you leave this page.
            </p>
            <code>{code}</code>
            <button
              onClick={() => {
                reveal("");
                tell("");
              }}
            >
              I saved my code
            </button>
          </div>
        ) : (
          <form data-path="account/recovery" onSubmit={update}>
            {current}
            {data.mfa && <FactorField />}
            <button disabled={saving}>
              {active ? "Replace recovery code" : "Generate recovery code"}
            </button>
          </form>
        )}
      </section>
      <section>
        <h2>Active sessions</h2>
        <p>
          Times are shown in your local time zone. Browser labels are
          approximate.
        </p>
        {data.sessions.map((s) => (
          <div className="row line" key={s.id}>
            <div>
              <strong>
                {s.device} {s.current ? "· This session" : ""}
              </strong>
              <p>
                Signed in{" "}
                {new Date((s.expires - 86400) * 1000).toLocaleString()}
              </p>
              <small>
                Expires {new Date(s.expires * 1000).toLocaleString()}
              </small>
            </div>
            {!s.current && (
              <form
                data-path={"sessions/" + s.id + "/revoke"}
                onSubmit={update}
              >
                <button disabled={saving}>Revoke session</button>
              </form>
            )}
          </div>
        ))}
      </section>
    </div>
  );
}
function AccessPanel({
  data,
  request,
  reload,
}: {
  data: Dashboard;
  request: SecurityRequest;
  reload: () => Promise<void>;
}) {
  const [query, search] = useState("");
  const [choice, choose] = useState<{ user: Member; action: string }>();
  const [notice, tell] = useState("");
  const [busy, wait] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!choice) return;
    wait(true);
    tell("");
    try {
      await request(
        "admin/users/" + choice.user.id + "/" + choice.action,
        Object.fromEntries(new FormData(e.currentTarget)),
      );
      choose(undefined);
      tell("Account access updated.");
      await reload();
    } catch (e) {
      tell((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return (
    <section className="reference">
      <h2>Accounts and activity</h2>
      <details>
        <summary>Manage users ({data.members.length})</summary>
        <input
          type="search"
          aria-label="Search usernames"
          placeholder="Search usernames"
          value={query}
          onChange={(e) => search(e.target.value)}
        />
        {data.members
          .filter((m) => m.username.includes(query.trim().toLowerCase()))
          .map((user) => (
            <div key={user.id} className="line">
              <div className="row">
                <div>
                  <strong>
                    {user.username} {user.self ? "· You" : ""}
                  </strong>
                  <br />
                  <small>
                    #{user.id} · {user.admin ? "Admin" : "Member"}{" "}
                    {user.suspended ? "· Suspended" : ""}
                  </small>
                </div>
                {!user.self && (
                  <div className="row">
                    {(user.suspended
                      ? ["restore"]
                      : [user.admin ? "demote" : "promote", "suspend"]
                    ).map((action) => (
                      <button
                        key={action}
                        disabled={busy}
                        onClick={() => {
                          choose({ user, action });
                          tell("");
                        }}
                      >
                        {action[0].toUpperCase() + action.slice(1)}
                      </button>
                    ))}
                  </div>
                )}
              </div>
              {choice?.user.id === user.id && (
                <form key={choice.action} onSubmit={submit}>
                  <p>
                    Confirm that you want to {choice.action}{" "}
                    <strong>{user.username}</strong>. This ends their active
                    sessions.{" "}
                    {choice.action === "promote" &&
                      "Admins can manage accounts and publish games and benchmarks."}
                  </p>
                  <label>
                    Your current password
                    <input
                      name="current"
                      type="password"
                      required
                      autoComplete="current-password"
                    />
                  </label>
                  {data.mfa && <FactorField />}
                  <div className="row">
                    <button className="primary" disabled={busy}>
                      Confirm {choice.action}
                    </button>
                    <button
                      disabled={busy}
                      type="button"
                      onClick={() => choose(undefined)}
                    >
                      Cancel
                    </button>
                  </div>
                  {notice && <p role="alert">{notice}</p>}
                </form>
              )}
            </div>
          ))}
        {!choice && notice && <p role="status">{notice}</p>}
      </details>
      <details>
        <summary>Recent admin actions</summary>
        {!data.audit.length && <p>No recorded actions yet.</p>}
        {data.audit.map((a) => (
          <div key={a.id} className="row line">
            <strong>
              {a.username} · {a.event} #{a.target}
            </strong>
            <small>{new Date(a.created * 1000).toLocaleString()}</small>
          </div>
        ))}
      </details>
    </section>
  );
}

function App() {
  const [challenge, askFactor] = useState(false);
  const [reset, recover] = useState(false);

  const [filter, filterBy] = useState("All");
  const [scope, setScope] = useState("All");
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
    if (
      (path === "auth/login" || path === "account/reset") &&
      value.detail === "Enter an authenticator or backup code"
    )
      askFactor(true);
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
    if (reset && path === "account/reset") {
      if (values.password !== values.confirm) {
        warn("New passwords must match.");
        return;
      }
      delete values.confirm;
    }
    wait(true);
    warn("");
    try {
      const response = await request(
        path,
        path === "results"
          ? { ...values, version: current?.id }
          : path.startsWith("pcs")
            ? nestParts(values)
            : values,
      );
      askFactor(false);
      recover(false);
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
          <h1>
            {reset
              ? "Reset password"
              : register
                ? "Create account"
                : "Welcome back"}
          </h1>
          <form
            key={reset ? "reset" : register ? "register" : "login"}
            data-path={
              reset
                ? "account/reset"
                : register
                  ? "auth/register"
                  : "auth/login"
            }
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
            {reset ? (
              <>
                <label>
                  Recovery code
                  <input
                    name="code"
                    autoComplete="off"
                    type="password"
                    required
                    maxLength={128}
                  />
                </label>
                <NewPassword />
              </>
            ) : (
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
            )}
            {challenge && !register && <FactorField />}
            {message}
            {send(
              reset
                ? "Reset password"
                : register
                  ? "Create account"
                  : "Sign in",
            )}
          </form>
          <button
            onClick={() => {
              signup(reset ? false : !register);
              askFactor(false);
              recover(false);
              warn("");
            }}
          >
            {register || reset ? "Back to sign in" : "Create account"}
          </button>
          {!register && !reset && (
            <button
              onClick={() => {
                askFactor(false);
                recover(true);
                warn("");
              }}
            >
              Use recovery code
            </button>
          )}
          {source}
        </section>
      </main>
    );
  const library = data.games.filter(
    (g) =>
      (scope === "All" || (scope === "Global") === (g.status === "global")) &&
      (g.title + " " + g.category)
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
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
          {order.map((i) => {
            if (i === 4 && !data.admin) return null;
            const t = tabs[i];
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
                {v.shared ? ` (${v.shared.owner})` : ""}
              </option>
            ))}
          </select>
          <button
            aria-pressed={tab === 6}
            onClick={() => {
              go(6);
              warn("");
            }}
          >
            <Search size={16} />
            Search
          </button>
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
                <div className="filters">
                  <button className="primary" onClick={() => go(3)}>
                    Detect my specs
                  </button>
                  <button
                    onClick={() => {
                      warn("");
                      open("Add PC");
                    }}
                  >
                    Type them in
                  </button>
                </div>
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
                    !current.shared && add("Upgrade PC")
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
                <PartList parts={spec.parts} />
                {current && (
                  <Sharing
                    key={`sharing-${current.pc}`}
                    build={current}
                    request={request}
                    reload={async () => {
                      choose(0);
                      set(await request("dashboard"));
                    }}
                  />
                )}
                {current && data.games.length > 0 && (
                  <Forecast
                    key={`forecast-${current.id}`}
                    version={current.id}
                    cpu={spec.cpu}
                    gpu={spec.gpu}
                    memory={spec.memory}
                    resolution={spec.resolution}
                    games={data.games}
                    request={request}
                    readOnly={current.shared?.level === "view"}
                  />
                )}
                {current && !current.shared && (
                  <Submissions
                    key={"s" + current.id}
                    version={current.id}
                    games={data.games.filter((g) => g.status === "global")}
                    request={request}
                    reload={async () => set(await request("dashboard"))}
                  />
                )}
                <section>
                  <div className="row">
                    <h2>
                      <ChartColumn />
                      Performance
                    </h2>
                    {current?.shared?.level !== "view" &&
                      (data.games.length ? add("Log result") : add("Add game"))}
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
          {tab === 5 &&
            (current ? (
              <Suspense fallback={<section className="skeleton" />}>
                <Analytics
                  versions={data.versions}
                  current={current.id}
                  games={data.games}
                  results={data.results}
                  request={request}
                />
              </Suspense>
            ) : (
              <section>
                <h2>Nothing to compare yet</h2>
                <p>Add a PC to see charts for its games and hardware.</p>
                {add("Add PC")}
              </section>
            ))}
          {tab === 4 && data.admin && (
            <>
              <ResearchAdmin
                games={data.games.filter((g) => g.status === "global")}
                request={request}
                reload={async () => set(await request("dashboard"))}
              />
              <GameAdmin
                games={data.games.filter((g) => g.status === "global")}
                request={request}
                reload={async () => set(await request("dashboard"))}
              />
              <AccessPanel
                data={data}
                request={request}
                reload={async () => set(await request("dashboard"))}
              />
              <BenchmarkAdmin
                games={data.games.filter((g) => g.status === "global")}
                records={data.benchmarks}
                request={request}
                reload={async () => set(await request("dashboard"))}
              />
              <section>
                <div className="row">
                  <h2>Global library</h2>
                  {add("Publish game")}
                </div>
                <p>
                  {data.games.filter((g) => g.status === "global").length}{" "}
                  published games · Visible to all members
                </p>
              </section>
              <section>
                <h2>Review submissions ({data.pending.length})</h2>
                <p>
                  Approval shares the title, category and link. Benchmark
                  records stay private.
                </p>
                {!data.pending.length && <p>No games waiting for review.</p>}
                {data.pending.map((g) => (
                  <div key={g.id} className="line row">
                    <div className="gameInfo">
                      <GameInfo game={g} />
                      <small>{g.url}</small>
                    </div>
                    <div className="row">
                      {["decline", "approve"].map((action) => (
                        <form
                          key={action}
                          onSubmit={submit}
                          data-path={"admin/games/" + g.id + "/" + action}
                        >
                          <button
                            disabled={busy}
                            className={action === "approve" ? "primary" : ""}
                          >
                            {action === "approve" ? "Approve" : "Keep private"}
                          </button>
                        </form>
                      ))}
                    </div>
                  </div>
                ))}
              </section>
            </>
          )}
          {tab === 1 && (
            <section>
              <div className="row">
                {library.length} games{add("Add game")}
              </div>
              <div className="filters">
                {["All", "Global", "Private"].map((f) => (
                  <button
                    key={f}
                    aria-pressed={scope === f}
                    onClick={() => setScope(f)}
                  >
                    {f}
                  </button>
                ))}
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
              {!library.length && <p>No games match this view.</p>}
              {library.map((g) => (
                <div className="line row" key={g.id}>
                  <GameInfo game={g} />
                  <small>
                    {data.results.filter((r) => r.game === g.id).length} results
                  </small>
                </div>
              ))}
            </section>
          )}
          {tab === 6 && (
            <SearchPage
              admin={data.admin}
              request={request}
              openHit={(hit) => {
                if (hit.kind === "Game") {
                  search(hit.title);
                  setScope("All");
                  go(1);
                } else if (hit.kind === "Member") {
                  go(4);
                } else {
                  choose(hit.id!);
                  go(0);
                }
              }}
            />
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
            <>
              <section>
                <form data-path="profile" onSubmit={submit}>
                  <label>
                    Display name
                    <input
                      name="display"
                      defaultValue={data.display}
                      required
                    />
                  </label>
                  {send("Save profile")}
                </form>
              </section>
              <Devices
                builds={latest
                  .filter((v) => !v.shared)
                  .map((v) => ({ pc: v.pc, name: v.spec.name }))}
                request={request}
                reload={async () => set(await request("dashboard"))}
              />
              <AccountSecurity
                data={data}
                request={request}
                reload={async () => set(await request("dashboard"))}
              />
              <DataTools
                request={request}
                reload={async () => set(await request("dashboard"))}
              />
              <section>
                {["logout", "logout?everywhere=true"].map((path, i) => (
                  <form key={path} data-path={path} onSubmit={submit}>
                    <button>{i ? "Sign out everywhere" : "Sign out"}</button>
                  </form>
                ))}
              </section>
            </>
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
              modal === "Publish game"
                ? "admin/games"
                : modal === "Add game"
                  ? "games"
                  : modal === "Log result"
                    ? "results"
                    : modal === "Upgrade PC"
                      ? "pcs?pc=" + current!.pc
                      : "pcs"
            }
            onSubmit={submit}
          >
            {modal === "Add game" || modal === "Publish game" ? (
              <>
                <p>
                  {modal === "Publish game"
                    ? "Publish immediately for all members."
                    : "Only you can use this game until an admin approves it. Its title, category and link go to the admin for review."}
                </p>
                <label>
                  Game title
                  <input list="titles" required name="title" />
                  <datalist id="titles">
                    {suggestions.map((t) => (
                      <option key={t}>{t}</option>
                    ))}
                  </datalist>
                </label>
                <label>
                  Category (optional)
                  <input name="category" maxLength={100} />
                </label>
                <label>
                  Official or store link (optional)
                  <input
                    type="url"
                    name="url"
                    placeholder="https://"
                    maxLength={2048}
                  />
                </label>
              </>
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
                  <div className="filters">
                    <button
                      type="button"
                      onClick={() => {
                        open("");
                        go(3);
                      }}
                    >
                      Detect my specs
                    </button>
                    <button type="button" onClick={() => usePreset(true)}>
                      Use Main Gaming PC preset
                    </button>
                  </div>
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
                          <HardwareInput
                            name={k}
                            value={initial?.[k]}
                            starters={data.hardware
                              .filter((h) => h.category === k)
                              .map((h) => h.model)}
                            request={request}
                          />
                        </>
                      )}
                    </label>
                  ))}
                </div>
                <PartInputs
                  key={"parts" + preset}
                  parts={modal === "Upgrade PC" ? spec?.parts : undefined}
                />
              </>
            )}
            {message}
            {send(modal === "Publish game" ? "Publish for everyone" : "Save")}
          </form>
        </dialog>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
