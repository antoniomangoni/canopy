import { cn } from "@/lib/utils";

// The Canopy icon, verdict and flag artwork, inlined so ink follows the text colour.
const raw = import.meta.glob<string>("../../assets/canopy/{icons,verdicts,flags}/*.svg", {
  query: "?raw",
  import: "default",
  eager: true,
});

const lib: Record<string, string> = {};
for (const [path, svg] of Object.entries(raw)) {
  const name = /canopy\/(.+)\.svg$/.exec(path)?.[1];
  if (!name) continue;
  lib[name] = svg
    .replace(/#1E1D24/gi, "currentColor")
    .replace(/\swidth="24"\sheight="24"/, ' width="100%" height="100%"')
    .replace(/role="img"\saria-label="[^"]*"/, 'aria-hidden="true" focusable="false"');
}

export function Glyph({
  name,
  size = 20,
  className,
}: {
  name: string;
  size?: number;
  className?: string;
}) {
  return (
    <span
      aria-hidden="true"
      className={cn("inline-block shrink-0 align-middle", className)}
      style={{ width: size, height: size }}
      dangerouslySetInnerHTML={{ __html: lib[name] ?? "" }}
    />
  );
}
