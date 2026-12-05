import { Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import wordmark from "@/assets/canopy/logo/canopy-wordmark-light.svg";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { downloadRecord } from "@/lib/canopy/export";
import { FLAGS } from "@/lib/canopy/flags";
import { setRole, useFine, useRole, type Role } from "@/lib/canopy/store";
import { cn } from "@/lib/utils";

import { Glyph } from "./Glyph";
import { Btn, btn, Tip } from "./ui";

export const SHELL = "mx-auto w-full max-w-[1440px] px-4 md:px-8 xl:px-16";

const navLink =
  "relative flex h-16 items-center gap-2 px-1 text-body-sm font-semibold text-subtle transition-colors duration-150 hover:text-ink";
const navActive =
  "text-ink after:absolute after:inset-x-0 after:bottom-0 after:h-0.5 after:rounded-full after:bg-ink";

export function exportRecord(day?: number | "all") {
  const n = downloadRecord(day);
  toast("Record exported", {
    description: `${n.toLocaleString("en-GB")} events with their hashes, ready for your auditor.`,
  });
}

export function Header() {
  const fine = useFine();
  const role = useRole();
  const navigate = useNavigate();
  const [raised, setRaised] = useState(false);
  const open = FLAGS.filter((f) => !fine[f.id]).length;

  useEffect(() => {
    const onScroll = () => setRaised(window.scrollY > 4);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      className={cn(
        "sticky top-0 z-40 border-b border-line-strong bg-surface transition-shadow duration-200",
        raised ? "shadow-elev-2" : "shadow-elev-1",
      )}
    >
      <div className={cn(SHELL, "flex h-16 items-center gap-4 md:gap-8")}>
        <Link to="/" className="shrink-0 rounded-sm" aria-label="Canopy, go to Today">
          <img src={wordmark} alt="Canopy" width={136} height={44} className="h-11 w-auto" />
        </Link>
        <nav aria-label="Main" className="flex items-center gap-4 md:gap-6">
          <Link
            to="/"
            className={navLink}
            activeProps={{ className: navActive }}
            activeOptions={{ exact: true }}
          >
            Today
          </Link>
          <Link to="/week" className={navLink} activeProps={{ className: navActive }}>
            Week
          </Link>
          <Link to="/flags" className={navLink} activeProps={{ className: navActive }}>
            Flags
            {open > 0 && (
              <span className="flex h-5 min-w-5 items-center justify-center rounded-full border border-flag-border bg-flag-bg px-1.5 font-mono text-data-sm text-flag">
                {open}
              </span>
            )}
          </Link>
          <Link to="/log" className={navLink} activeProps={{ className: navActive }}>
            Log
          </Link>
        </nav>
        <div className="ml-auto flex items-center gap-2">
          <Tip
            label={
              open > 0
                ? `${open} ${open === 1 ? "flag needs" : "flags need"} you`
                : "Nothing needs you"
            }
          >
            <Link
              to="/flags"
              aria-label={open > 0 ? `${open} flags need you` : "Nothing needs you"}
              className={cn(btn({ variant: "secondary", icon: true }), "relative max-sm:hidden")}
            >
              <Glyph
                name="icons/alerts"
                size={22}
                className={open === 0 ? "[&_circle]:fill-ghost" : ""}
              />
            </Link>
          </Tip>
          <Btn variant="secondary" onClick={() => exportRecord()} className="max-md:hidden">
            <Glyph name="icons/export" size={20} />
            Export for auditor
          </Btn>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button
                type="button"
                aria-label={`Account: Jacklyn, viewing as ${role}`}
                className="flex h-10 items-center gap-2 rounded-full border border-line-strong bg-surface py-1 pr-3 pl-1 shadow-elev-1 transition-shadow hover:shadow-elev-2"
              >
                <span className="flex size-8 items-center justify-center rounded-full bg-ink text-caption font-semibold text-primary-foreground">
                  JL
                </span>
                <span className="text-caption font-semibold text-ink capitalize">{role}</span>
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent
              align="end"
              className="w-60 rounded-md border-line p-2 shadow-elev-3"
            >
              <DropdownMenuLabel className="pb-0 text-body-sm font-semibold">
                Linden Café
              </DropdownMenuLabel>
              <p className="px-2 pb-2 text-caption text-subtle">Sat 5 Dec 2026 · Jacklyn Loke</p>
              <DropdownMenuSeparator />
              <DropdownMenuLabel className="label-overline pt-2">View as</DropdownMenuLabel>
              <DropdownMenuRadioGroup
                value={role}
                onValueChange={(v) => {
                  const next = v as Role;
                  setRole(next);
                  void navigate({ to: next === "auditor" ? "/log" : "/" });
                }}
              >
                <DropdownMenuRadioItem value="owner" className="rounded-sm text-body-sm">
                  Owner · glance and act
                </DropdownMenuRadioItem>
                <DropdownMenuRadioItem value="auditor" className="rounded-sm text-body-sm">
                  Auditor · check the record
                </DropdownMenuRadioItem>
              </DropdownMenuRadioGroup>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </header>
  );
}
