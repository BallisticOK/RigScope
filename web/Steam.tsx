import { useEffect, useState, type FormEvent } from "react";
import { hours, type SteamInfo } from "./steamInfo";

type Request = (path: string, body?: object) => Promise<any>;

/** What Steam's return address means, shown once after the browser comes back. */
export const outcomes: Record<string, string> = {
  connected: "Steam is connected.",
  taken: "That Steam account is already connected to another RigScope account.",
  failed: "Steam did not confirm the sign-in. Try again.",
  expired: "That Steam sign-in expired or was started elsewhere. Try again.",
  suspended: "This account is suspended.",
  closed: "New accounts are closed. Sign in and connect Steam in your profile.",
};
/** Read the result and drop it from the address so a refresh does not repeat it. */
export function takeOutcome() {
  const result = new URLSearchParams(location.search).get("steam") ?? "";
  if (result) history.replaceState(null, "", "/");
  return result;
}

export function SteamSignIn({
  outcome,
  request,
  done,
}: {
  outcome: string;
  request: Request;
  done: () => Promise<void>;
}) {
  const [available, allow] = useState(false);
  const [step, move] = useState(outcome);
  const [notice, tell] = useState(outcomes[outcome] ?? "");
  const [busy, wait] = useState(false);
  useEffect(() => {
    request("steam/options")
      .then((r) => allow(r.signIn))
      .catch(() => {});
  }, []);
  async function run(work: () => Promise<void>) {
    wait(true);
    tell("");
    try {
      await work();
    } catch (e) {
      tell((e as Error).message);
      wait(false);
    }
  }
  if (!available) return null;
  const start = () =>
    run(async () => location.assign((await request("steam/login", {})).url));
  return (
    <div className="steamEntry">
      {step === "factor" ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const body = Object.fromEntries(new FormData(e.currentTarget));
            run(async () => {
              await request("steam/factor", body);
              await done();
            });
          }}
        >
          <p>Steam confirmed it is you. Your account also needs a code.</p>
          <label>
            Authenticator or backup code
            <input
              name="factor"
              type="password"
              autoComplete="one-time-code"
              required
              maxLength={80}
            />
          </label>
          <button className="primary" disabled={busy}>
            Finish signing in
          </button>
        </form>
      ) : step === "new" ? (
        <>
          <p>
            This Steam account is new here. Already have a RigScope account?
            Sign in above and connect Steam in your profile instead.
          </p>
          <button
            className="primary"
            disabled={busy}
            onClick={() =>
              run(async () => {
                await request("steam/create", {});
                await done();
              })
            }
          >
            Create account with Steam
          </button>
          <button onClick={() => move("")}>Not now</button>
        </>
      ) : (
        <button disabled={busy} onClick={start}>
          Sign in with Steam
        </button>
      )}
      {notice && <p role="alert">{notice}</p>}
    </div>
  );
}

export function SteamPanel({
  info,
  password,
  mfa,
  request,
  reload,
}: {
  info?: SteamInfo;
  password: boolean;
  mfa: boolean | null;
  request: Request;
  reload: () => Promise<void>;
}) {
  const [notice, tell] = useState("");
  const [busy, wait] = useState(false);
  if (!info || (!info.signIn && !info.linked)) return null;
  async function act(work: () => Promise<string | void>) {
    wait(true);
    tell("");
    try {
      tell((await work()) ?? "");
      await reload();
    } catch (e) {
      tell((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const connect = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.currentTarget));
    act(async () => location.assign((await request("steam/link", body)).url));
  };
  return (
    <section className="stack">
      <div className="row">
        <h2>Steam</h2>
        <small>
          {info.linked ? `Connected ${info.name ?? ""}` : "Not connected"}
        </small>
      </div>
      {!info.linked ? (
        <>
          <p>
            You sign in on Steam's own page, so RigScope never sees your Steam
            password. It reads your owned games and playtime. Admins see which
            titles members own and how many own them, not who.
          </p>
          <form onSubmit={connect}>
            <label>
              Your RigScope password
              <input
                name="current"
                type="password"
                autoComplete="current-password"
                required
                minLength={12}
                maxLength={128}
              />
            </label>
            {mfa && (
              <label>
                Authenticator or backup code
                <input name="factor" autoComplete="one-time-code" required />
              </label>
            )}
            <button className="primary" disabled={busy}>
              Connect Steam
            </button>
          </form>
        </>
      ) : (
        <>
          {info.synced ? (
            <dl className="stats">
              <div>
                <dt>Games owned</dt>
                <dd>{info.total.toLocaleString()}</dd>
              </div>
              <div>
                <dt>Total playtime</dt>
                <dd>{hours(info.minutes)}</dd>
              </div>
              <div>
                <dt>Last two weeks</dt>
                <dd>{hours(info.recent)}</dd>
              </div>
              <div>
                <dt>Waiting for an admin</dt>
                <dd>{info.waiting.toLocaleString()}</dd>
              </div>
            </dl>
          ) : (
            <p>
              {info.games
                ? "Your games have not been read yet."
                : "Sign-in works. Game import is not set up on this server yet."}
            </p>
          )}
          {info.others.length > 0 && (
            <details>
              <summary>Owned games not in the global library yet</summary>
              {info.others.map((g) => (
                <div className="line row" key={g.app}>
                  <strong>{g.title}</strong>
                  <small>
                    {hours(g.minutes)} ·{" "}
                    {g.state === "declined"
                      ? "Not added"
                      : "Waiting for review"}
                  </small>
                </div>
              ))}
            </details>
          )}
          <div className="filters">
            {info.games && (
              <button
                className="primary"
                disabled={busy}
                onClick={() =>
                  act(async () => {
                    const r = await request("steam/refresh", {});
                    return `${r.games} games read from Steam.`;
                  })
                }
              >
                {busy ? "Working…" : "Refresh games"}
              </button>
            )}
            <button
              disabled={busy || !password}
              onClick={() =>
                act(async () => {
                  await request("steam/disconnect", {});
                  return "Steam disconnected. Its games and playtime were removed.";
                })
              }
            >
              Disconnect Steam
            </button>
          </div>
          {!password && (
            <p>Set a password below before you disconnect Steam.</p>
          )}
          <p>
            {info.synced &&
              `Updated ${new Date(info.synced * 1000).toLocaleString()}. `}
            RigScope is not affiliated with Valve.
          </p>
        </>
      )}
      <p role="status">{notice}</p>
    </section>
  );
}

type Waiting = {
  items: { app: number; title: string; owners: number }[];
  total: number;
  size: number;
};
export function SteamAdmin({
  request,
  reload,
}: {
  request: Request;
  reload: () => Promise<void>;
}) {
  const [list, set] = useState<Waiting>();
  const [query, search] = useState("");
  const [state, view] = useState("pending");
  const [page, turn] = useState(1);
  const [chosen, choose] = useState<number[]>([]);
  const [notice, tell] = useState("");
  const [busy, wait] = useState(false);
  const [version, again] = useState(0);
  useEffect(() => {
    let closed = false;
    const timer = window.setTimeout(() => {
      request(
        "admin/steam?" +
          new URLSearchParams({ q: query, state, page: String(page) }),
      )
        .then((r) => {
          if (closed) return;
          set(r);
          choose([]);
        })
        .catch((e) => !closed && tell(e.message));
    }, 200);
    return () => {
      closed = true;
      window.clearTimeout(timer);
    };
  }, [query, state, page, version]);
  async function act(action: string) {
    wait(true);
    tell("");
    try {
      const r = await request("admin/steam/" + action, { apps: chosen });
      tell(
        `${r.done} ${action === "approve" ? "published. Artwork follows shortly" : "declined"}.` +
          (r.skipped
            ? ` ${r.skipped} skipped, the title is already in use.`
            : ""),
      );
      turn(1);
      again((n) => n + 1);
      await reload();
    } catch (e) {
      tell((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const items = list?.items ?? [];
  const pages = Math.ceil((list?.total ?? 0) / (list?.size ?? 1));
  return (
    <section className="stack">
      <h2>Games from Steam libraries ({list?.total ?? 0})</h2>
      <p>
        Titles members own that are not in the global library. Approving one
        publishes it for everyone and makes it available for FPS estimates.
      </p>
      <div className="forecastControls">
        <label>
          Find a title
          <input
            type="search"
            maxLength={80}
            value={query}
            onChange={(e) => {
              turn(1);
              search(e.target.value);
            }}
          />
        </label>
        <label>
          Show
          <select
            value={state}
            onChange={(e) => {
              turn(1);
              view(e.target.value);
            }}
          >
            <option value="pending">Waiting</option>
            <option value="declined">Declined</option>
          </select>
        </label>
      </div>
      {!items.length && <p>No Steam titles here.</p>}
      {items.length > 0 && (
        <label className="row">
          <input
            type="checkbox"
            checked={chosen.length === items.length}
            onChange={(e) =>
              choose(e.target.checked ? items.map((x) => x.app) : [])
            }
          />
          Select this page
        </label>
      )}
      {items.map((x) => (
        <label className="row line" key={x.app}>
          <input
            type="checkbox"
            checked={chosen.includes(x.app)}
            onChange={(e) =>
              choose((old) =>
                e.target.checked
                  ? [...old, x.app]
                  : old.filter((a) => a !== x.app),
              )
            }
          />
          <strong className="gameInfo">{x.title}</strong>
          <small>
            {x.owners} {x.owners === 1 ? "owner" : "owners"}
          </small>
        </label>
      ))}
      <div className="filters">
        <button
          className="primary"
          disabled={busy || !chosen.length}
          onClick={() => act("approve")}
        >
          Approve {chosen.length || ""} selected
        </button>
        {state === "pending" && (
          <button
            disabled={busy || !chosen.length}
            onClick={() => act("decline")}
          >
            Decline selected
          </button>
        )}
        {pages > 1 && (
          <>
            <button disabled={page <= 1} onClick={() => turn(page - 1)}>
              Previous
            </button>
            <span>
              Page {page} of {pages}
            </span>
            <button disabled={page >= pages} onClick={() => turn(page + 1)}>
              Next
            </button>
          </>
        )}
      </div>
      <p role="status">{notice}</p>
    </section>
  );
}
