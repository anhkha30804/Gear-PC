"use client";

import type {ReactNode} from "react";
import {usePathname} from "@/i18n/navigation";
import type {Locale} from "@/i18n/routing";

import {AssistantFloatingWidget} from "@/features/assistant/components/assistant-floating-widget";
import {AI_FEATURES_ENABLED} from "@/lib/config/features";
import {SiteFooter} from "./site-footer";
import {SiteHeader} from "./site-header";

export function LocaleChrome({locale, children}: {locale: Locale; children: ReactNode}) {
  const pathname = usePathname();
  const isAdmin = pathname === "/admin" || pathname.startsWith("/admin/");
  const isAssistant = AI_FEATURES_ENABLED && pathname === "/assistant";

  return (
    <div className={isAssistant ? "flex h-dvh min-h-0 flex-col overflow-hidden" : "flex min-h-dvh flex-col"}>
      {!isAdmin ? <SiteHeader locale={locale} /> : null}
      <main className={isAssistant ? "flex min-h-0 flex-1 overflow-hidden" : "flex-1"}>{children}</main>
      {!isAdmin && !isAssistant ? <SiteFooter /> : null}
      {AI_FEATURES_ENABLED && !isAdmin && !isAssistant ? <AssistantFloatingWidget /> : null}
    </div>
  );
}
