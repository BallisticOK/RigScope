import {
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type ReactNode,
} from "react";

/** The page is kept in the address, so refresh and Back work. */
export const slugs = [
  "overview",
  "library",
  "history",
  "profile",
  "admin",
  "analytics",
  "search",
];
const read = () => Math.max(0, slugs.indexOf(location.hash.slice(2)));
export function usePage() {
  const [page, set] = useState(read);
  useEffect(() => {
    const follow = () => set(read());
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, []);
  const go = (next: number) => {
    set(next);
    if (next !== read()) location.hash = "/" + slugs[next];
    window.scrollTo(0, 0);
  };
  return [page, go] as const;
}

/** A long page with an index beside it that follows the reader. */
export function Sections({ items }: { items: [string, ReactNode][] }) {
  const [active, mark] = useState<string | undefined>(items[0]?.[0]);
  const root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const watch = new IntersectionObserver(
      (seen) => {
        const first = seen.find((x) => x.isIntersecting);
        if (first) mark((first.target as HTMLElement).dataset.part);
      },
      { rootMargin: "-20% 0px -70% 0px" },
    );
    root.current
      ?.querySelectorAll("[data-part]")
      .forEach((part) => watch.observe(part));
    return () => watch.disconnect();
  }, [items.length]);
  return (
    <div className="indexed" ref={root}>
      <div className="index">
        {items.map(([name]) => (
          <button
            key={name}
            aria-current={active === name}
            onClick={() => {
              mark(name);
              root.current
                ?.querySelector(`[data-part="${name}"]`)
                ?.scrollIntoView({ block: "start" });
            }}
          >
            {name}
          </button>
        ))}
      </div>
      <div className="parts">
        {items.map(([name, part]) => (
          <div key={name} data-part={name}>
            {part}
          </div>
        ))}
      </div>
    </div>
  );
}

export type Command = { group: string; name: string; run: () => void };

/** Ctrl+K: jump to any page, PC, game or action by typing part of its name. */
export function Palette({
  commands,
  fallback,
}: {
  commands: Command[];
  fallback: (text: string) => void;
}) {
  const [open, show] = useState(false);
  const [text, type] = useState("");
  const [at, move] = useState(0);
  useEffect(() => {
    const listen = (e: globalThis.KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== "k") return;
      e.preventDefault();
      if (document.querySelector("dialog[open]:not(.palette)")) return;
      type("");
      move(0);
      show((old) => !old);
    };
    window.addEventListener("keydown", listen);
    return () => window.removeEventListener("keydown", listen);
  }, []);
  if (!open) return null;
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  const found = commands
    .filter((c) => {
      const name = `${c.group} ${c.name}`.toLowerCase();
      return words.every((w) => name.includes(w));
    })
    .slice(0, 12);
  if (text.trim())
    found.push({
      group: "Search",
      name: `Everything matching “${text.trim()}”`,
      run: () => fallback(text.trim()),
    });
  const chosen = Math.min(at, found.length - 1);
  const run = (c?: Command) => {
    if (!c) return;
    show(false);
    c.run();
  };
  const press = (e: KeyboardEvent) => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (step) {
      e.preventDefault();
      move((chosen + step + found.length) % found.length);
    } else if (e.key === "Enter") {
      e.preventDefault();
      run(found[chosen]);
    }
  };
  return (
    <dialog
      className="palette"
      aria-label="Command menu"
      ref={(el) => {
        if (el && !el.open) el.showModal();
      }}
      onClose={() => show(false)}
      onClick={(e) => e.target === e.currentTarget && show(false)}
    >
      <input
        autoFocus
        role="combobox"
        aria-label="Type a command"
        aria-expanded="true"
        aria-controls="commands"
        aria-activedescendant={"command" + chosen}
        placeholder="Go to a page, PC, game or action"
        value={text}
        onKeyDown={press}
        onChange={(e) => {
          type(e.target.value);
          move(0);
        }}
      />
      <div id="commands" role="listbox" aria-label="Commands">
        {found.map((c, i) => (
          <div
            key={c.group + c.name + i}
            id={"command" + i}
            role="option"
            aria-selected={i === chosen}
            onMouseMove={() => i !== chosen && move(i)}
            onClick={() => run(c)}
          >
            {c.name}
            <span>{c.group}</span>
          </div>
        ))}
      </div>
    </dialog>
  );
}
