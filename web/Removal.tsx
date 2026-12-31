import { useState, type FormEvent, type ReactNode } from "react";

type Request = (path: string, body?: object) => Promise<unknown>;

function useRemoval(request: Request, path: string, done: () => Promise<void>) {
  const [error, warn] = useState("");
  const [busy, wait] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.currentTarget));
    wait(true);
    warn("");
    try {
      await request(path, body);
      await done();
    } catch (e) {
      warn((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return { error, busy, submit };
}

export function DeletePc({
  pc,
  name,
  request,
  done,
}: {
  pc: number;
  name: string;
  request: Request;
  done: () => Promise<void>;
}) {
  const { error, busy, submit } = useRemoval(request, `pcs/${pc}/delete`, done);
  return (
    <section className="stack">
      <details>
        <summary>Delete this PC</summary>
        <p>
          Removes {name} with every saved version, logged result and estimate,
          and ends sharing. Results that were already approved for the public
          list stay there. This cannot be undone.
        </p>
        <form onSubmit={submit}>
          <label>
            Type “{name}” to confirm
            <input name="name" required autoComplete="off" />
          </label>
          <button className="danger" disabled={busy}>
            Delete PC
          </button>
        </form>
        {error && <p role="alert">{error}</p>}
      </details>
    </section>
  );
}

export function DeleteAccount({
  username,
  password,
  factor,
  request,
  done,
}: {
  username: string;
  password: boolean;
  factor: ReactNode;
  request: Request;
  done: () => Promise<void>;
}) {
  const { error, busy, submit } = useRemoval(request, "account/delete", done);
  return (
    <section>
      <h2>Delete account</h2>
      <details>
        <summary>Permanently delete my account</summary>
        <p>
          Deletes your PCs, results, estimates, private games, Steam library and
          sign-in details. Published games and approved results stay without
          your name. Copies in server backups remain until those are replaced.
          This cannot be undone, so export your data first if you want to keep
          it.
        </p>
        <form onSubmit={submit}>
          <label>
            Type your username “{username}” to confirm
            <input name="username" required autoComplete="off" />
          </label>
          {password ? (
            <label>
              Password for account deletion
              <input
                type="password"
                name="current"
                required
                maxLength={128}
                autoComplete="current-password"
              />
            </label>
          ) : (
            <p>You need to have signed in with Steam in the last 15 minutes.</p>
          )}
          {factor}
          <button className="danger" disabled={busy}>
            Delete my account
          </button>
        </form>
        {error && <p role="alert">{error}</p>}
      </details>
    </section>
  );
}
