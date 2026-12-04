import { Link, NavLink, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { Menu, Plus } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button, buttonVariants } from "@/components/ui/button";
import { Sheet } from "@/components/ui/sheet";
import { HealthIndicator } from "@/components/layout/health-indicator";
import { BackendBanner } from "@/components/layout/backend-banner";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/verify", label: "Verify", end: false },
  { to: "/prompts", label: "Prompt Lab", end: false },
  { to: "/history", label: "History", end: false },
  { to: "/about", label: "About", end: false },
];

function navLinkClasses(active: boolean) {
  return cn(
    "relative inline-flex items-center rounded-md px-3 py-2 text-sm transition-colors",
    active
      ? "font-medium text-ink after:absolute after:inset-x-3 after:-bottom-px after:h-0.5 after:bg-accent"
      : "text-ink-secondary hover:bg-canvas hover:text-ink",
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="skip-link">
        Skip to main content
      </a>

      <header className="sticky top-0 z-30 border-b border-line bg-surface">
        <div className="mx-auto flex h-16 w-full max-w-content items-center justify-between gap-4 px-5 sm:px-6 lg:px-10">
          <div className="flex min-w-0 items-center gap-6">
            <Link
              to="/"
              className="flex shrink-0 items-baseline gap-3 rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-4"
              aria-label="CiteGuard home"
            >
              <span className="font-serif text-[1.4rem] font-medium leading-none tracking-[-0.02em] text-ink">
                CiteGuard
              </span>
              <span className="hidden border-l border-line pl-3 text-2xs text-ink-muted lg:inline">
                Evidence-first
              </span>
            </Link>

            <nav aria-label="Primary" className="hidden items-center gap-0.5 md:flex">
              {NAV_ITEMS.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) => navLinkClasses(isActive)}
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
          </div>

          <div className="flex shrink-0 items-center gap-2 sm:gap-3">
            <HealthIndicator />
            <Link
              to="/verify"
              className={cn(buttonVariants({ size: "default" }), "hidden h-10 px-3.5 sm:inline-flex")}
            >
              <Plus aria-hidden="true" />
              New audit
            </Link>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="md:hidden"
              aria-label="Open navigation menu"
              aria-expanded={menuOpen}
              aria-controls="mobile-navigation"
              onClick={() => setMenuOpen(true)}
            >
              <Menu aria-hidden="true" />
            </Button>
          </div>
        </div>

        <BackendBanner />
      </header>

      <main id="main" tabIndex={-1} className="flex-1">
        <div className="mx-auto w-full max-w-content px-5 py-8 sm:px-6 sm:py-10 lg:px-10 lg:py-12">
          {children}
        </div>
      </main>

      <footer className="border-t border-line bg-surface">
        <div className="mx-auto flex w-full max-w-content flex-col gap-4 px-5 py-8 sm:flex-row sm:items-end sm:justify-between sm:px-6 lg:px-10">
          <div>
            <p className="font-serif text-lg font-medium text-ink">CiteGuard</p>
            <p className="mt-1 max-w-md text-xs leading-relaxed text-ink-muted">
              Evidence first. An absence of provider records is not proof that a work does not exist,
              and a match is not a claim about what the work says.
            </p>
          </div>
          <nav aria-label="Secondary" className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs">
            <Link to="/about" className="text-ink-secondary underline-offset-4 hover:text-ink hover:underline">
              About and methodology
            </Link>
            <Link to="/history" className="text-ink-secondary underline-offset-4 hover:text-ink hover:underline">
              Audit history
            </Link>
            <span className="text-ink-muted">Local-first workspace</span>
          </nav>
        </div>
      </footer>

      <Sheet
        open={menuOpen}
        onOpenChange={setMenuOpen}
        title="CiteGuard"
        description="Evidence-first reference verification."
        className="sm:max-w-sm"
      >
        <div id="mobile-navigation" className="flex flex-col px-4 py-4">
          <nav aria-label="Mobile" className="flex flex-col">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setMenuOpen(false)}
                className={({ isActive }) =>
                  cn(
                    "rounded-md px-3 py-3 text-sm transition-colors",
                    isActive
                      ? "bg-accent-soft font-medium text-accent"
                      : "text-ink-secondary hover:bg-canvas hover:text-ink",
                  )
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <div className="mt-4 border-t border-line pt-4">
            <Link
              to="/verify"
              onClick={() => setMenuOpen(false)}
              className={cn(buttonVariants({ size: "default" }), "w-full")}
            >
              <Plus aria-hidden="true" />
              New audit
            </Link>
          </div>
          <div className="mt-6 border-t border-line pt-4">
            <HealthIndicator variant="mobile" />
          </div>
        </div>
      </Sheet>
    </div>
  );
}
