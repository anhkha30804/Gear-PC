"use client";

import {Bot, Maximize2, Plus, X} from "lucide-react";
import dynamic from "next/dynamic";
import {useTranslations} from "next-intl";
import {useState} from "react";

import {Button, buttonVariants} from "@/components/ui/button";
import {Popover, PopoverContent, PopoverTitle, PopoverTrigger} from "@/components/ui/popover";
import {useProductBySlug} from "@/features/catalog/queries";
import {Link, usePathname} from "@/i18n/navigation";
import {cn} from "@/lib/utils";
import {useAssistant} from "../assistant-provider";
import {ChatHeader} from "./chat-header";

const ChatView = dynamic(() => import("./chat-view").then((module) => module.ChatView));

/** Pages with their own task, where a chat button is in the way. */
const HIDDEN_ON = ["/assistant", "/admin", "/login", "/register", "/forgot-password", "/checkout", "/payment"];

function productSlugOf(pathname: string) {
  const segment = /^\/products\/([^/]+)/.exec(pathname)?.[1];
  if (!segment) return "";
  try {
    return decodeURIComponent(segment);
  } catch {
    return segment;
  }
}

/** "Ask AI" on every shop page: a panel on a wide screen; a phone goes to the full page, which leaves room for its keyboard. */
export function AssistantFloatingWidget() {
  const pathname = usePathname();
  const t = useTranslations("assistant");
  const common = useTranslations("common");
  const {chat} = useAssistant();
  const [open, setOpen] = useState(false);
  const product = useProductBySlug(open ? productSlugOf(pathname) : "");

  if (HIDDEN_ON.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`))) return null;

  const launcher = cn(
    "fixed right-4 bottom-4 z-40 h-12 gap-2 rounded-full px-4 shadow-lg ring-1 ring-primary/20 sm:right-5 sm:bottom-5",
    // Clears the total bar these pages keep at the bottom of the screen.
    pathname === "/build-pc" && "bottom-20 sm:bottom-20 lg:bottom-5",
    pathname === "/cart" && "bottom-20 sm:bottom-20 lg:bottom-24",
  );
  return (
    <>
      <Link href="/assistant" aria-label={t("floatingOpen")} className={cn(buttonVariants(), launcher, "size-12 p-0 sm:hidden")}>
        <Bot className="size-5" aria-hidden="true" />
      </Link>
      <Popover
        open={open}
        onOpenChange={(next, details) => {
          // Reading the page behind the panel must not close it.
          if (!next && (details.reason === "outside-press" || details.reason === "focus-out")) return;
          if (next) chat.resume();
          setOpen(next);
        }}
      >
        <PopoverTrigger render={<Button type="button" className={cn(launcher, "hidden sm:inline-flex")} />}>
          {open ? <X className="size-5" aria-hidden="true" /> : <Bot className="size-5" aria-hidden="true" />}
          {open ? common("close") : t("floatingOpen")}
        </PopoverTrigger>
        <PopoverContent
          side="top"
          align="end"
          sideOffset={12}
          className="h-[min(42rem,calc(100dvh-7rem))] w-[26rem] gap-0 overflow-hidden rounded-2xl p-0 shadow-xl"
        >
          <ChatHeader title={<PopoverTitle className="truncate text-sm font-semibold">{t("chatTitle")}</PopoverTitle>}>
            <Button type="button" variant="ghost" size="icon-lg" aria-label={t("newConversation")} title={t("newConversation")} onClick={chat.reset}>
              <Plus aria-hidden="true" />
            </Button>
            <Link
              href="/assistant"
              onClick={() => setOpen(false)}
              aria-label={t("openFullPage")}
              title={t("openFullPage")}
              className={buttonVariants({variant: "ghost", size: "icon-lg"})}
            >
              <Maximize2 aria-hidden="true" />
            </Link>
            <Button type="button" variant="ghost" size="icon-lg" aria-label={common("close")} title={common("close")} onClick={() => setOpen(false)}>
              <X aria-hidden="true" />
            </Button>
          </ChatHeader>
          <ChatView compact productName={product.data?.name} />
        </PopoverContent>
      </Popover>
    </>
  );
}
