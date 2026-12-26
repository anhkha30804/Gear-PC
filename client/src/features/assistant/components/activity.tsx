import {CheckCircle2, Search, Sparkles, WifiOff} from "lucide-react";
import {useTranslations} from "next-intl";

import {Spinner} from "@/components/ui/spinner";
import {cn} from "@/lib/utils";

/** What the assistant is doing while there is no text to show yet. */
export function Activity({phase}: {phase: "thinking" | "searching" | "recovering"}) {
  const t = useTranslations("assistant");
  const steps =
    phase === "recovering"
      ? [{icon: WifiOff, label: t("recovering")}]
      : [{icon: Sparkles, label: t("activity.understand")}, ...(phase === "searching" ? [{icon: Search, label: t("searching")}] : [])];

  return (
    <div role="status" className="rounded-xl border border-border/60 bg-muted/25 px-3 py-2.5 text-xs">
      <p className="flex items-center gap-2 font-medium">
        <Spinner className="size-3.5 text-primary" />
        {t("thinking")}
      </p>
      <ul className="mt-2 space-y-1.5 border-l border-border/70 pl-3">
        {steps.map(({icon: Icon, label}, index) => {
          const active = index === steps.length - 1;
          const StepIcon = active ? Icon : CheckCircle2;
          return (
            <li key={label} className={cn("flex items-center gap-2", active ? "text-foreground" : "text-muted-foreground")}>
              <StepIcon className={cn("size-3.5 shrink-0", active && "text-primary")} aria-hidden="true" />
              {label}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
