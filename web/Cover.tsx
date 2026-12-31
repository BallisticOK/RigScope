import { useState } from "react";
import {
  Car,
  Crosshair,
  Gamepad2,
  Map,
  Mountain,
  Swords,
  TreePine,
  type LucideIcon,
} from "lucide-react";
import type { GameDetails } from "./Research";

const looks: [RegExp, LucideIcon, number][] = [
  [/racing|driving/i, Car, 20],
  [/survival|sandbox/i, TreePine, 130],
  [/competitive|shooter/i, Crosshair, 350],
  [/far cry|assassin/i, Mountain, 45],
  [/open world|rockstar/i, Map, 205],
  [/action|adventure/i, Swords, 265],
];
export function look(category = "") {
  const [, Icon, hue] = looks.find(([match]) => match.test(category)) ?? [
    null,
    Gamepad2,
    170,
  ];
  return { Icon, hue };
}

/** Store artwork, or a drawn cover when there is none or it fails to load. */
export function Cover({
  game: g,
}: {
  game: { title: string; category?: string; details?: GameDetails };
}) {
  const [broken, fail] = useState("");
  const { Icon, hue } = look(g.category);
  const image = g.details?.image;
  return (
    <div
      className="art"
      style={{
        background: `linear-gradient(135deg, hsl(${hue} 45% 26%), hsl(${hue + 40} 50% 10%))`,
      }}
    >
      {image && image !== broken ? (
        <img
          src={image}
          alt=""
          loading="lazy"
          decoding="async"
          onError={() => fail(image)}
        />
      ) : (
        <div className="drawn" aria-hidden="true">
          <Icon size={40} strokeWidth={1.4} />
          {g.title}
        </div>
      )}
    </div>
  );
}
