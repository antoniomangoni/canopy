import { Link } from "@tanstack/react-router";
import { toast } from "sonner";

import { flagEvent, type Flag } from "@/lib/canopy/flags";
import { short } from "@/lib/canopy/record";
import { markFine, reopen, useFine, useRole } from "@/lib/canopy/store";
import { cn } from "@/lib/utils";

import { Glyph } from "./Glyph";
import { Btn, btn, Card, ConfChip, FineChip, FlagChip, Tip } from "./ui";

export function tickFlag(flag: Flag) {
  markFine(flag.id);
  toast("Marked as resolved", {
    description: `${flag.title}. The record keeps it.`,
    action: { label: "Undo", onClick: () => reopen(flag.id) },
  });
}

export function FlagMeta({ flag }: { flag: Flag }) {
  const role = useRole();
  const ev = flagEvent(flag);
  if (role !== "auditor" || !ev) return null;
  return (
    <p className="font-mono text-data-sm text-subtle">
      rule · {flag.logRule} · #{ev.n.toLocaleString("en-GB")} · {short(ev.hash)}
    </p>
  );
}

export function FlagChips({ flag }: { flag: Flag }) {
  const fine = useFine()[flag.id];
  return (
    <div className="flex min-w-0 flex-wrap items-center gap-2">
      <FlagChip flag={flag} />
      {flag.confidential && <ConfChip />}
      {fine && <FineChip />}
    </div>
  );
}

export function FlagActions({ flag, showTrace = true }: { flag: Flag; showTrace?: boolean }) {
  const fine = useFine()[flag.id];
  return (
    <div className="flex flex-wrap items-center gap-2">
      {showTrace && (
        <Link to="/trace/$flagId" params={{ flagId: flag.id }} className={btn({ variant: "primary" })}>
          <Glyph name="icons/zoom" size={20} />
          See the trace
        </Link>
      )}
      {fine ? (
        <>
          <span className="text-caption text-subtle">
            Resolved by {fine.by} at {fine.at}
          </span>
          <Btn variant="quiet" onClick={() => reopen(flag.id)}>
            Reopen
          </Btn>
        </>
      ) : (
        <Tip label="Resolve">
          <Btn
            variant="secondary"
            icon
            aria-label={`Resolve: ${flag.title}`}
            onClick={(e) => {
              e.stopPropagation();
              tickFlag(flag);
            }}
          >
            <Glyph name="icons/tick" size={22} />
          </Btn>
        </Tip>
      )}
    </div>
  );
}

/** The owner's main object: chips, a plain sentence, why, and two calm actions. */
export function FlagCard({
  flag,
  onShow,
  active = false,
  className,
}: {
  flag: Flag;
  onShow?: () => void;
  active?: boolean;
  className?: string;
}) {
  return (
    <Card
      onClick={onShow}
      className={cn(
        "flex flex-col gap-3 p-5 transition-[box-shadow,transform,border-color] duration-150 ease-out",
        onShow && "cursor-pointer hover:-translate-y-px hover:shadow-elev-2",
        active && "border-flag-border shadow-elev-2",
        className,
      )}
    >
      <div className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-3">
        <FlagChips flag={flag} />
        <span className="pt-1.5 text-caption whitespace-nowrap text-subtle">{flag.meta}</span>
      </div>
      {onShow ? (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onShow();
          }}
          className="rounded-sm text-left text-title font-semibold text-ink"
          aria-label={`${flag.title}. Show on the map`}
        >
          {flag.title}
        </button>
      ) : (
        <h3 className="text-title font-semibold text-ink">{flag.title}</h3>
      )}
      <p className="line-clamp-3 text-body-sm text-copy">{flag.body}</p>
      <FlagMeta flag={flag} />
      <div onClick={(e) => e.stopPropagation()}>
        <FlagActions flag={flag} />
      </div>
    </Card>
  );
}
