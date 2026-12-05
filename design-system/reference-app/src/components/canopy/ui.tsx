import { cva, type VariantProps } from "class-variance-authority";
import type { ComponentProps, ReactNode } from "react";

import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import type { Flag } from "@/lib/canopy/flags";
import { cn } from "@/lib/utils";

import { Glyph } from "./Glyph";

export const btn = cva(
  "inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-full px-4 text-body-sm font-semibold whitespace-nowrap transition-[background-color,box-shadow,transform] duration-150 ease-out disabled:pointer-events-none disabled:opacity-40 aria-disabled:pointer-events-none aria-disabled:opacity-40",
  {
    variants: {
      variant: {
        primary:
          "bg-ink text-primary-foreground shadow-elev-1 hover:bg-ink-hover hover:shadow-elev-2 active:translate-y-px active:shadow-press",
        secondary:
          "border-[1.5px] border-ink bg-transparent text-ink hover:bg-surface hover:shadow-elev-1 active:translate-y-px active:bg-inset",
        quiet: "text-ink hover:bg-inset active:bg-divider",
        selected: "bg-inset text-ink shadow-well",
      },
      icon: {
        true: "w-10 px-0",
        false: "",
      },
    },
    compoundVariants: [
      {
        variant: "secondary",
        icon: true,
        class: "border border-line-strong bg-surface shadow-elev-1 hover:shadow-elev-2",
      },
    ],
    defaultVariants: { variant: "primary", icon: false },
  },
);

type BtnProps = ComponentProps<"button"> & VariantProps<typeof btn>;
export function Btn({ className, variant, icon, type = "button", ...props }: BtnProps) {
  return <button type={type} className={cn(btn({ variant, icon }), className)} {...props} />;
}

export function Tip({ label, children }: { label: string; children: ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>{children}</TooltipTrigger>
      <TooltipContent className="rounded-sm bg-ink px-2 py-1 text-caption text-primary-foreground shadow-elev-3">
        {label}
      </TooltipContent>
    </Tooltip>
  );
}

export function Card({ className, ...props }: ComponentProps<"div">) {
  return (
    <div
      className={cn("rounded-xl border border-line bg-surface shadow-elev-1", className)}
      {...props}
    />
  );
}

const chip =
  "inline-flex h-7 shrink-0 items-center gap-1 rounded-full border pr-3 pl-2 text-chip font-semibold whitespace-nowrap";

export function FlagChip({
  flag,
  count,
  className,
}: {
  flag: Pick<Flag, "glyph" | "label">;
  count?: number;
  className?: string;
}) {
  return (
    <span className={cn(chip, "border-flag-border bg-flag-bg text-flag", className)}>
      <Glyph name={flag.glyph} size={18} />
      {count === undefined ? flag.label : `${count} ${flag.label.toLowerCase()}`}
    </span>
  );
}

export function ConfChip({ className }: { className?: string }) {
  return (
    <span className={cn(chip, "border-conf-border bg-conf-bg text-conf", className)}>
      <Glyph name="flags/confidential-tag-light" size={18} />
      Confidential
    </span>
  );
}

export function FineChip({ className }: { className?: string }) {
  return (
    <span className={cn(chip, "border-line-strong bg-surface text-subtle", className)}>
      <Glyph name="icons/tick" size={18} />
      Resolved
    </span>
  );
}

export function JudgedTag({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex h-4 items-center rounded-full border border-look bg-look-bg px-1.5 font-mono text-data-xs text-look",
        className,
      )}
    >
      judged
    </span>
  );
}

export function NotClearedTag({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex h-5 items-center gap-1 rounded-full border border-flag-border bg-flag-bg pr-2 pl-1 font-mono text-data-xs whitespace-nowrap text-flag",
        className,
      )}
    >
      <Glyph name="flags/not-cleared-tag-light" size={14} />
      not cleared for this
    </span>
  );
}

export function Overline({ className, ...props }: ComponentProps<"h2">) {
  return <h2 className={cn("label-overline", className)} {...props} />;
}

/** The title of one section of a screen: the same size everywhere, with its Canopy icon. */
export function SectionTitle({
  icon,
  className,
  children,
  ...props
}: ComponentProps<"h2"> & { icon?: string }) {
  return (
    <h2
      className={cn("flex min-w-0 items-center gap-2 text-h4 font-semibold text-ink", className)}
      {...props}
    >
      {icon && <Glyph name={icon} size={24} />}
      <span className="min-w-0">{children}</span>
    </h2>
  );
}
