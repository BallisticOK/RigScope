import {
  lazy,
  Suspense,
  useState,
  useEffect,
  type FormEvent,
  type ReactNode,
} from "react";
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
  Star,
} from "lucide-react";
import "@fontsource/barlow/400.css";
import "@fontsource/barlow/600.css";
import "@fontsource/barlow-condensed/500.css";
import "@fontsource/barlow-condensed/700.css";
import "./style.css";
import { Forecast, BenchmarkAdmin, type Reviewed } from "./Forecast";
import { Palette, Sections, slugs, usePage, type Command } from "./Shell";
import {
  outcomes,
  SteamAdmin,
  SteamPanel,
  SteamSignIn,
  takeOutcome,
} from "./Steam";
import type { SteamInfo } from "./steamInfo";
import { Library } from "./Library";
import { Announce, Notices, NoticeSettings } from "./Notices";
import { DeleteAccount, DeletePc } from "./Removal";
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
type Favourites = { games: number[]; pcs: number[] };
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
  username: string;
  password: boolean;
  mfaAvailable: boolean;
  sessions: { id: number; device: string; expires: number; current: boolean }[];
  recoveryUntil: number | null;
  admin: boolean;
  pending: Game[];
  display: string;
  favourites: Favourites;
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
  "Games",
  "Build history",
  "Profile",
  "Admin",
  "Analytics",
  "Search",
];
// Navigation order. Search opens from the header. Admin only appears for administrators.
const order = [1, 0, 5, 2, 3, 4];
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
      {data.password ? (
        <Authenticator data={data} request={request} reload={reload} />
      ) : (
        <FirstPassword request={request} reload={reload} />
      )}
      {notice && (
        <p className="securityNotice" role="status">
          {notice}
        </p>
      )}
      {data.password && (
        <>
          <section>
            <h2>Change password</h2>
            <p>
              Changing your password signs out other sessions and invalidates
              your recovery code.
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
                  Save this code now. It will disappear when you leave this
                  page.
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
        </>
      )}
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

let posts = 0;
let posting: Promise<unknown> = Promise.resolve();
/** Changing a password or signing in replaces the session, so a read that was
 * already on its way can be refused. Ask again before treating it as signed out. */
async function callApi(path: string, body?: object) {
  if (body) {
    const reply = fetch("/api/" + path, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-RigScope": "1" },
      body: JSON.stringify(body),
    });
    posting = reply.catch(() => {}).then(() => posts++);
    return reply;
  }
  for (;;) {
    const before = posts;
    const reply = await fetch("/api/" + path);
    if (reply.status !== 401) return reply;
    await posting;
    if (before === posts) return reply;
  }
}
const outcome = takeOutcome();
const latestOf = (all: Snapshot[]) =>
  all.filter((v, i) => all.findIndex((x) => x.pc === v.pc) === i);

/** What an upgrade changed, compared with the version before it. */
function Changes({ now, before }: { now: Snapshot; before?: Snapshot }) {
  if (!before) return <p>First saved version</p>;
  const parts = [
    ["CPU", "cpu"],
    ["GPU", "gpu"],
    ["Memory", "memory"],
    ["Storage", "storage"],
    ["Motherboard", "motherboard"],
    ["Display", "resolution"],
  ] as const;
  const moved = parts.filter(([, k]) => now.spec[k] !== before.spec[k]);
  if (!moved.length) return <p>No change to the main parts</p>;
  return (
    <dl className="diff">
      {moved.map(([label, k]) => (
        <div key={k}>
          <dt>{label}</dt>
          <dd>
            <del>{before.spec[k]}</del>
            <ins>{now.spec[k]}</ins>
          </dd>
        </div>
      ))}
    </dl>
  );
}

function FirstPassword({
  request,
  reload,
}: {
  request: SecurityRequest;
  reload: () => Promise<void>;
}) {
  const [notice, tell] = useState("");
  return (
    <section>
      <h2>Set a password</h2>
      <p>
        You sign in with Steam only. A password gives you a second way in, and
        you need one for two-factor authentication or to disconnect Steam. Your
        username is shown under Account.
      </p>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          const body = Object.fromEntries(new FormData(e.currentTarget));
          if (body.password !== body.confirm)
            return tell("New passwords must match.");
          try {
            await request("account/password/first", {
              password: body.password,
            });
            await reload();
          } catch (error) {
            tell((error as Error).message);
          }
        }}
      >
        <NewPassword />
        <button className="primary">Set password</button>
      </form>
      {notice && <p role="alert">{notice}</p>}
    </section>
  );
}
function App() {
  const [challenge, askFactor] = useState(false);
  const [reset, recover] = useState(false);
  const [tab, go] = usePage();
  const [steam, setSteam] = useState<SteamInfo>();
  const [wanted, want] = useState("");
  const [filter, filterBy] = useState("All");
  const [query, search] = useState("");
  const [data, set] = useState<Dashboard | null>(),
    [error, warn] = useState(""),
    [chosen, choose] = useState(0),
    [modal, open] = useState(""),
    [busy, wait] = useState(false),
    [preset, usePreset] = useState(false),
    [register, signup] = useState(false);
  async function request(path: string, body?: object) {
    const r = await callApi(path, body);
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
  const reload = async () => set(await request("dashboard"));
  useEffect(() => {
    reload().catch((e) => warn(e.message));
  }, []);
  const readSteam = async () => {
    const info: SteamInfo = await request("steam");
    setSteam(info);
    return info;
  };
  useEffect(() => {
    setSteam(undefined);
    if (!data?.username) return;
    if (outcomes[outcome]) go(3);
    readSteam()
      .then(async (info) => {
        if (!info.stale) return;
        await request("steam/refresh", {});
        await readSteam();
      })
      .catch(() => {});
  }, [data?.username]);
  // Favourite PCs come first, so one of them opens by default.
  const latest = latestOf(data?.versions ?? []).sort(
    (a, b) =>
      Number(data!.favourites.pcs.includes(b.pc)) -
      Number(data!.favourites.pcs.includes(a.pc)),
  );
  const current = data?.versions.find((v) => v.id === chosen) ?? latest[0];
  const star = async (kind: keyof Favourites, id: number, on: boolean) => {
    try {
      const favourites = await request("favourites", { kind, id, on });
      set((old) => old && { ...old, favourites });
    } catch (e) {
      warn((e as Error).message);
    }
  };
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
          <p className="shout">How will your PC run it?</p>
          <p>
            See the FPS and system requirements of your games on your own
            hardware.
          </p>
        </div>
        <section>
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
          {!reset && (
            <SteamSignIn outcome={outcome} request={request} done={reload} />
          )}
          {source}
        </section>
      </main>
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
  const global = data.games.filter((g) => g.status === "global");
  const start = (name: string) => {
    warn("");
    open(name);
  };
  const commands: Command[] = [
    ...order
      .filter((i) => i !== 4 || data.admin)
      .map((i) => ({ group: "Page", name: tabs[i], run: () => go(i) })),
    { group: "Action", name: "Add PC", run: () => start("Add PC") },
    { group: "Action", name: "Add game", run: () => start("Add game") },
    { group: "Action", name: "Connect Steam", run: () => go(3) },
    ...latest.map((v) => ({
      group: "PC",
      name: v.spec.name,
      run: () => {
        choose(v.id);
        go(0);
      },
    })),
    ...data.games.map((g) => ({
      group: "Game",
      name: g.title,
      run: () => {
        search(g.title);
        go(1);
      },
    })),
  ];
  return (
    <div className="layout">
      <Palette
        commands={commands}
        fallback={(text) => {
          want(text);
          go(6);
        }}
      />
      <header className="bar">
        {logo}
        <nav>
          {order.map((i) =>
            i === 4 && !data.admin ? null : (
              <button
                key={tabs[i]}
                aria-current={i === tab ? "page" : undefined}
                onClick={() => {
                  go(i);
                  warn("");
                }}
              >
                {tabs[i]}
              </button>
            ),
          )}
        </nav>
        <div className="tools">
          <button
            aria-current={tab === 6 ? "page" : undefined}
            onClick={() => {
              want("");
              go(6);
              warn("");
            }}
          >
            <Search size={16} />
            Search
            <kbd aria-hidden="true">Ctrl K</kbd>
          </button>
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
          {add("Add PC")}
          <Notices
            key={data.username}
            request={request}
            visit={(slug) => {
              reload().catch((e) => warn(e.message));
              go(Math.max(0, slugs.indexOf(slug)));
            }}
          />
        </div>
      </header>
      <main>
        <article>
          <h1 className={tab === 0 && spec ? "crumb" : ""}>{tabs[tab]}</h1>
          {!modal && message}
          {tab === 0 &&
            (!spec ? (
              <div className="blank">
                <h2>Start with your PC</h2>
                <p>
                  Save your current hardware to track upgrades and compare game
                  performance.
                </p>
                <div className="filters">
                  <button className="primary" onClick={() => go(3)}>
                    Detect my specs
                  </button>
                  <button onClick={() => start("Add PC")}>Type them in</button>
                </div>
              </div>
            ) : (
              <>
                <div className="sheet">
                  <div>
                    <h2>{spec.name}</h2>
                    <p>
                      {spec.status}, version{" "}
                      {history.length - history.indexOf(current)} of{" "}
                      {history.length}, saved {current.created.slice(0, 10)}
                    </p>
                    <div className="filters">
                      {current === history[0] ? (
                        !current.shared && add("Upgrade PC")
                      ) : (
                        <button onClick={() => choose(history[0].id)}>
                          Return to latest
                        </button>
                      )}
                      <button
                        aria-pressed={data.favourites.pcs.includes(current.pc)}
                        onClick={() =>
                          star(
                            "pcs",
                            current.pc,
                            !data.favourites.pcs.includes(current.pc),
                          )
                        }
                      >
                        <Star
                          size={16}
                          fill={
                            data.favourites.pcs.includes(current.pc)
                              ? "currentColor"
                              : "none"
                          }
                        />
                        Favourite PC
                      </button>
                      {history.length > 1 && (
                        <button onClick={() => go(2)}>Compare versions</button>
                      )}
                    </div>
                  </div>
                  <dl>
                    {[
                      ["CPU", spec.cpu],
                      ["GPU", spec.gpu],
                      ["Memory", spec.memory],
                      ["Storage", spec.storage],
                      ["Motherboard", spec.motherboard],
                      ["Display", spec.resolution],
                    ].map(([label, value]) => (
                      <div key={label}>
                        <dt>{label}</dt>
                        <dd>{value}</dd>
                      </div>
                    ))}
                  </dl>
                </div>
                {spec.notes && <p>{spec.notes}</p>}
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
                    <h2>Logged results</h2>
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
                {current && !current.shared && (
                  <DeletePc
                    key={`delete-${current.pc}`}
                    pc={current.pc}
                    name={history[0].spec.name}
                    request={request}
                    done={async () => {
                      choose(0);
                      await reload();
                    }}
                  />
                )}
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
            <Sections
              items={[
                [
                  "Game requests",
                  <>
                    <section>
                      <h2>Review submissions ({data.pending.length})</h2>
                      <p>
                        Approval shares the title, category and link. Benchmark
                        records stay private.
                      </p>
                      {!data.pending.length && (
                        <p>No games waiting for review.</p>
                      )}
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
                                  className={
                                    action === "approve" ? "primary" : ""
                                  }
                                >
                                  {action === "approve"
                                    ? "Approve"
                                    : "Keep private"}
                                </button>
                              </form>
                            ))}
                          </div>
                        </div>
                      ))}
                    </section>
                  </>,
                ],
                [
                  "Steam libraries",
                  <SteamAdmin request={request} reload={reload} />,
                ],
                [
                  "Research",
                  <ResearchAdmin
                    games={global}
                    request={request}
                    reload={reload}
                  />,
                ],
                [
                  "Game catalogue",
                  <>
                    <section>
                      <div className="row">
                        <h2>Global library</h2>
                        {add("Publish game")}
                      </div>
                      <p>
                        {global.length} published games, visible to all members
                      </p>
                    </section>
                    <GameAdmin
                      games={global}
                      request={request}
                      reload={reload}
                    />
                  </>,
                ],
                [
                  "Benchmarks",
                  <BenchmarkAdmin
                    games={global}
                    records={data.benchmarks}
                    request={request}
                    reload={reload}
                  />,
                ],
                [
                  "Members",
                  <AccessPanel data={data} request={request} reload={reload} />,
                ],
                ["Announcement", <Announce request={request} />],
              ]}
            />
          )}
          {tab === 1 && (
            <Library
              games={data.games}
              results={data.results}
              build={current}
              steam={steam}
              query={query}
              search={search}
              request={request}
              favourites={data.favourites.games}
              star={(id, on) => star("games", id, on)}
              add={add("Add game")}
            />
          )}
          {tab === 6 && (
            <SearchPage
              key={wanted}
              start={wanted}
              admin={data.admin}
              request={request}
              openHit={(hit) => {
                if (hit.kind === "Game") {
                  search(hit.title);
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
            <>
              {!current && <p>Add a PC to begin.</p>}
              <ol className="timeline">
                {history.map((v, i) => (
                  <li key={v.id} aria-current={v.id === current?.id}>
                    <div>
                      <strong>V{history.length - i}</strong>
                      <time>{v.created.slice(0, 10)}</time>
                    </div>
                    <div>
                      <h2>{v.spec.gpu}</h2>
                      <p>
                        {v.spec.cpu}, {v.spec.memory}
                      </p>
                      <Changes now={v} before={history[i + 1]} />
                    </div>
                    <button
                      onClick={() => {
                        choose(v.id);
                        go(0);
                      }}
                    >
                      Open V{history.length - i}
                    </button>
                  </li>
                ))}
              </ol>
            </>
          )}
          {tab === 3 && (
            <Sections
              items={
                [
                  [
                    "Account",
                    <section>
                      <h2>{data.display}</h2>
                      <p>Username: {data.username}</p>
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
                      <div className="filters">
                        {["logout", "logout?everywhere=true"].map((path, i) => (
                          <form key={path} data-path={path} onSubmit={submit}>
                            <button>
                              {i ? "Sign out everywhere" : "Sign out"}
                            </button>
                          </form>
                        ))}
                      </div>
                    </section>,
                  ],
                  steam &&
                    (steam.signIn || steam.linked) && [
                      "Steam",
                      <>
                        {outcomes[outcome] && (
                          <p role="status">{outcomes[outcome]}</p>
                        )}
                        <SteamPanel
                          info={steam}
                          password={data.password}
                          mfa={data.mfa}
                          request={request}
                          reload={async () => {
                            await Promise.all([readSteam(), reload()]);
                          }}
                        />
                      </>,
                    ],
                  [
                    "Devices",
                    <Devices
                      builds={latest
                        .filter((v) => !v.shared)
                        .map((v) => ({ pc: v.pc, name: v.spec.name }))}
                      request={request}
                      reload={reload}
                    />,
                  ],
                  [
                    "Security",
                    <AccountSecurity
                      data={data}
                      request={request}
                      reload={reload}
                    />,
                  ],
                  ["Notifications", <NoticeSettings request={request} />],
                  [
                    "Your data",
                    <>
                      <DataTools request={request} reload={reload} />
                      <DeleteAccount
                        username={data.username}
                        password={data.password}
                        factor={data.mfa && <FactorField />}
                        request={request}
                        done={async () => {
                          go(0);
                          choose(0);
                          await reload();
                        }}
                      />
                    </>,
                  ],
                ].filter(Boolean) as [string, ReactNode][]
              }
            />
          )}
        </article>
        <footer>
          <span>
            {latest.length} PCs, {data.games.length} games,{" "}
            {data.results.length} logged results
          </span>
          {source}
        </footer>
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
