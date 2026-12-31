type Played = { minutes: number; recent: number; played: number };
export type SteamInfo = {
  signIn: boolean;
  games: boolean;
  linked: boolean;
  name: string | null;
  synced: number | null;
  stale: boolean;
  total: number;
  minutes: number;
  recent: number;
  owned: Record<string, Played>;
  waiting: number;
  others: ({ app: number; title: string; state: string } & Played)[];
};
export const hours = (minutes: number) =>
  minutes < 60
    ? `${minutes} min`
    : `${(minutes / 60).toLocaleString(undefined, { maximumFractionDigits: minutes < 600 ? 1 : 0 })} h`;
