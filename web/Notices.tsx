import { useEffect, useRef, useState } from "react";
import { Bell, X } from "lucide-react";

type Notice = {
  id: number;
  kind: string;
  text: string;
  page: string;
  created: number;
  seen: boolean;
};
type Feed = {
  items: Notice[];
  unread: number;
  kinds: Record<string, string>;
  muted: string[];
};
type Request = (path: string, body?: object) => Promise<any>;

/** The bell in the header. Checks for news every minute while the page is visible. */
export function Notices({
  request,
  visit,
}: {
  request: Request;
  visit: (page: string) => void;
}) {
  const [feed, set] = useState<Feed>();
  const [open, show] = useState(false);
  const panel = useRef<HTMLDialogElement>(null);
  const read = () =>
    request("notices")
      .then((found) => set(found))
      .catch(() => {});
  useEffect(() => {
    read();
    const check = () => document.visibilityState === "visible" && read();
    const timer = window.setInterval(check, 60000);
    document.addEventListener("visibilitychange", check);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", check);
    };
  }, []);
  useEffect(() => {
    if (open) panel.current?.showModal();
  }, [open]);
  const items = feed?.items ?? [];
  const unread = feed?.unread ?? 0;
  const close = async () => {
    show(false);
    if (!unread || !items[0]) return;
    await request("notices/read", { until: items[0].created }).catch(() => {});
    await read();
  };
  return (
    <>
      <button
        className="bell"
        aria-label={unread ? `Notifications, ${unread} new` : "Notifications"}
        onClick={() => show(true)}
      >
        <Bell size={18} />
        {unread > 0 && <span aria-hidden="true">{unread}</span>}
      </button>
      {open && (
        <dialog
          ref={panel}
          className="notices"
          aria-label="Notifications"
          onClose={close}
          onClick={(e) =>
            e.target === e.currentTarget && e.currentTarget.close()
          }
        >
          <div className="row">
            <h2>Notifications</h2>
            <button aria-label="Close" onClick={() => panel.current?.close()}>
              <X size={18} />
            </button>
          </div>
          {!items.length && (
            <p>
              Nothing yet. Finished estimates, reviewed results and changes to
              your PCs show up here.
            </p>
          )}
          <ul>
            {items.map((n) => (
              <li key={n.id} className={n.seen ? "" : "new"}>
                <button
                  onClick={() => {
                    panel.current?.close();
                    visit(n.page);
                  }}
                >
                  {n.text}
                  <small>
                    {n.seen ? "" : "New, "}
                    {new Date(n.created * 1000).toLocaleString([], {
                      dateStyle: "medium",
                      timeStyle: "short",
                    })}
                  </small>
                </button>
              </li>
            ))}
          </ul>
        </dialog>
      )}
    </>
  );
}

export function NoticeSettings({ request }: { request: Request }) {
  const [feed, set] = useState<Feed>();
  const [notice, tell] = useState("");
  useEffect(() => {
    request("notices")
      .then((found) => set(found))
      .catch((e) => tell(e.message));
  }, []);
  async function toggle(kind: string, on: boolean) {
    if (!feed) return;
    const muted = feed.muted.filter((k) => k !== kind);
    if (!on) muted.push(kind);
    set({ ...feed, muted });
    try {
      await request("notices/preferences", { muted });
      tell("Saved.");
    } catch (e) {
      set(feed);
      tell((e as Error).message);
    }
  }
  return (
    <section>
      <h2>Notifications</h2>
      <p>Choose what the bell tells you about. Changes apply to new events.</p>
      {feed &&
        Object.entries(feed.kinds).map(([kind, name]) => (
          <label key={kind} className="check">
            <input
              type="checkbox"
              checked={!feed.muted.includes(kind)}
              onChange={(e) => toggle(kind, e.target.checked)}
            />
            {name}
          </label>
        ))}
      {notice && <p role="status">{notice}</p>}
    </section>
  );
}

export function Announce({ request }: { request: Request }) {
  const [notice, tell] = useState("");
  return (
    <section>
      <h2>Announcement</h2>
      <p>
        Sends a notification to every account, for example before maintenance.
      </p>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          const form = e.currentTarget;
          try {
            await request(
              "admin/announcements",
              Object.fromEntries(new FormData(form)),
            );
            form.reset();
            tell("Sent.");
          } catch (error) {
            tell((error as Error).message);
          }
        }}
      >
        <label>
          Message
          <input
            name="text"
            required
            minLength={3}
            maxLength={300}
            autoComplete="off"
          />
        </label>
        <button className="primary">Send to everyone</button>
      </form>
      {notice && <p role="status">{notice}</p>}
    </section>
  );
}
