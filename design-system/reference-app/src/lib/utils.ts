import { clsx, type ClassValue } from "clsx";
import { extendTailwindMerge } from "tailwind-merge";

// Canopy's type scale and elevation names, so `text-data text-ink` keeps both classes.
const twMerge = extendTailwindMerge({
  extend: {
    classGroups: {
      "font-size": [
        {
          text: [
            "display", "h1", "h2", "h3", "h4", "title", "lead", "body", "body-sm",
            "caption", "chip", "data", "data-sm", "data-xs",
          ],
        },
      ],
      shadow: [{ shadow: ["elev-1", "elev-2", "elev-3", "well", "press", "halo-flag"] }],
    },
  },
});

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
