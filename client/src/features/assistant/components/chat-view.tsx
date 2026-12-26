"use client";

import {ArrowDown, ArrowUpRight, Sparkles} from "lucide-react";
import {useTranslations} from "next-intl";
import {useCallback, useEffect, useRef, useState} from "react";

import {Button} from "@/components/ui/button";
import {ErrorMessage} from "@/components/ui/error-message";
import {Skeleton} from "@/components/ui/skeleton";
import {cn} from "@/lib/utils";
import {useAssistant} from "../assistant-provider";
import {Composer} from "./composer";
import {LiveTurnView, TurnView} from "./turn-view";

/** On the messages and on the box to write in, so that both columns leave the same room for the scrollbar. */
const SCROLLBAR = "[scrollbar-color:var(--border)_transparent] [scrollbar-gutter:stable_both-edges] [scrollbar-width:thin]";
const NEAR_BOTTOM_PX = 80;
const ANSWER_TOP_GAP_PX = 16;

/** The messages and the box to write in. `productName`: the product on the page behind the floating panel. */
export function ChatView({initialText, notice, productName, compact = false}: {initialText?: string; notice?: string; productName?: string; compact?: boolean}) {
  const t = useTranslations("assistant");
  const common = useTranslations("common");
  const {chat, signedIn, setSignInOpen} = useAssistant();
  const {turns, live, busy, loading, loadError, hasOlder, conversationId} = chat;
  const scroller = useRef<HTMLDivElement>(null);
  const follows = useRef(true);
  const wasLive = useRef(false);
  /** Text put in the box for the customer: a question about a product, or the suggestion a visitor chose before signing in. */
  const [draft, setDraft] = useState({text: initialText, version: 0});
  const [away, setAway] = useState(false);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [olderError, setOlderError] = useState<unknown>(null);
  const lastTurnId = turns.at(-1)?.id;
  const empty = !loading && !loadError && !turns.length && !live;
  const padding = compact ? "px-4" : "px-4 sm:px-6";

  const {send: sendMessage} = chat;
  const send = useCallback(
    (text: string) => {
      if (!signedIn) {
        setSignInOpen(true);
        return false;
      }
      follows.current = true;
      sendMessage(text);
      return true;
    },
    [sendMessage, setSignInOpen, signedIn],
  );

  const fill = useCallback((text: string) => setDraft(({version}) => ({text, version: version + 1})), []);
  const askAbout = useCallback((name: string) => fill(t("askProduct", {name})), [fill, t]);

  function toBottom() {
    const box = scroller.current;
    if (box) box.scrollTop = box.scrollHeight;
  }

  useEffect(() => {
    if (follows.current) toBottom();
  }, [live, loading]);

  // Once answered, show the answer from its start: the cards below it would push it out of view.
  useEffect(() => {
    if (live) {
      wasLive.current = true;
      return;
    }
    if (!wasLive.current) return;
    wasLive.current = false;
    const box = scroller.current;
    const last = box?.querySelector("[data-turn]:last-of-type");
    // Not scrollIntoView: it also scrolls what is around the box, and pushed the whole page up.
    if (follows.current && box && last) box.scrollTop += last.getBoundingClientRect().top - box.getBoundingClientRect().top - ANSWER_TOP_GAP_PX;
  }, [live, lastTurnId]);

  function onScroll() {
    const box = scroller.current;
    if (!box) return;
    const near = box.scrollHeight - box.scrollTop - box.clientHeight < NEAR_BOTTOM_PX;
    follows.current = near;
    setAway(!near);
  }

  async function showOlder() {
    const box = scroller.current;
    const fromBottom = box ? box.scrollHeight - box.scrollTop : 0;
    setLoadingOlder(true);
    setOlderError(null);
    try {
      await chat.loadOlder();
      // Keep the message that was on screen where it is.
      requestAnimationFrame(() => {
        if (box) box.scrollTop = box.scrollHeight - fromBottom;
      });
    } catch (error) {
      setOlderError(error);
    } finally {
      setLoadingOlder(false);
    }
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col bg-[radial-gradient(circle_at_50%_0%,oklch(0.55_0.22_257/0.05),transparent_60%)]">
      <div className="relative min-h-0 flex-1">
        <div ref={scroller} onScroll={onScroll} className={cn("h-full overflow-y-auto overscroll-contain", SCROLLBAR)}>
          <div className={cn("mx-auto flex min-h-full w-full max-w-4xl flex-col py-5", padding)}>
            {notice ? <p className="mb-4 rounded-lg border bg-muted/50 px-3 py-2 text-sm">{notice}</p> : null}
            {loading ? <LoadingTurns /> : null}
            {loadError ? (
              <div className="space-y-3">
                <p className="text-sm font-medium">{t("loadFailed")}</p>
                <ErrorMessage error={loadError} />
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="outline" size="lg" onClick={() => conversationId && void chat.open(conversationId)}>
                    {common("retry")}
                  </Button>
                  <Button type="button" variant="ghost" size="lg" onClick={chat.reset}>
                    {t("newConversation")}
                  </Button>
                </div>
              </div>
            ) : null}
            {empty ? <Starters compact={compact} onSend={(text) => (send(text) ? undefined : fill(text))} /> : null}
            {hasOlder ? (
              <div className="mb-6 flex flex-col items-center gap-2">
                <Button type="button" variant="outline" size="lg" disabled={loadingOlder} onClick={() => void showOlder()}>
                  {t("older")}
                </Button>
                {olderError ? <ErrorMessage error={olderError} /> : null}
              </div>
            ) : null}
            <div role="log" aria-label={t("title")} className="space-y-6">
              {turns.map((turn) => (
                <TurnView key={turn.id} turn={turn} isLast={!live && turn.id === lastTurnId} compact={compact} onSend={send} onAskAbout={askAbout} />
              ))}
              {live ? <LiveTurnView live={live} onRetry={chat.retry} onSignIn={() => setSignInOpen(true)} /> : null}
            </div>
          </div>
        </div>
        {away && !empty ? (
          <Button
            type="button"
            variant="outline"
            className="absolute bottom-3 left-1/2 size-9 -translate-x-1/2 rounded-full shadow-md"
            aria-label={t("toBottom")}
            onClick={toBottom}
          >
            <ArrowDown aria-hidden="true" />
          </Button>
        ) : null}
      </div>
      <div className={cn("shrink-0 overflow-y-hidden", SCROLLBAR)}>
        <div className={cn("mx-auto w-full max-w-4xl pt-2 pb-[max(0.75rem,env(safe-area-inset-bottom))]", padding)}>
          {productName ? (
            <div className="mb-2 flex items-center justify-between gap-2 rounded-xl border border-primary/20 bg-primary/[0.04] py-1.5 pr-1.5 pl-3 text-xs">
              <p className="min-w-0 truncate text-muted-foreground">
                <span className="font-medium text-foreground">{t("viewingProduct")}:</span> {productName}
              </p>
              <Button type="button" variant="outline" size="sm" className="border-primary/30 text-primary hover:bg-primary/10" onClick={() => askAbout(productName)}>
                {t("askAboutThis")}
              </Button>
            </div>
          ) : null}
          <Composer key={draft.version} initialText={draft.text} busy={busy || loading} onSend={send} />
          <p className="mt-1.5 text-center text-xs text-muted-foreground">{t("disclaimer")}</p>
        </div>
      </div>
    </div>
  );
}

function Starters({compact, onSend}: {compact: boolean; onSend: (text: string) => void}) {
  const t = useTranslations("assistant");
  const texts = [t("starters.build"), t("starters.part"), t("starters.work"), ...(compact ? [] : [t("starters.saved")])];
  return (
    <div className={cn("mx-auto my-auto flex w-full flex-col items-center text-center", compact ? "gap-3" : "max-w-2xl gap-4")}>
      <span className={cn("flex items-center justify-center rounded-2xl bg-primary/10 text-primary shadow-xs ring-1 ring-primary/20", compact ? "size-10" : "size-12")}>
        <Sparkles className={compact ? "size-5" : "size-6"} aria-hidden="true" />
      </span>
      <div className="space-y-1">
        <h2 className={cn("font-bold tracking-tight text-balance", compact ? "text-base" : "text-xl sm:text-2xl")}>{t("emptyTitle")}</h2>
        <p className={cn("text-pretty text-muted-foreground", compact ? "text-xs leading-5" : "text-sm leading-6")}>{t("emptyDescription")}</p>
      </div>
      <ul className={cn("mt-1 grid w-full gap-2", !compact && "sm:grid-cols-2")}>
        {texts.map((text) => (
          <li key={text}>
            <button
              type="button"
              onClick={() => onSend(text)}
              className="group flex h-full min-h-11 w-full cursor-pointer items-center justify-between gap-2 rounded-xl border border-border/80 bg-card/80 px-3.5 py-2.5 text-left text-sm leading-snug font-medium shadow-2xs transition hover:border-primary/40 hover:bg-primary/[0.04] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
            >
              <span className="line-clamp-2">{text}</span>
              <ArrowUpRight className="size-4 shrink-0 text-muted-foreground transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-primary" aria-hidden="true" />
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function LoadingTurns() {
  const common = useTranslations("common");
  return (
    <div role="status" aria-label={common("loading")} className="space-y-4">
      <Skeleton className="ml-auto h-11 w-2/3 rounded-2xl" />
      <Skeleton className="h-4 w-full" />
      <Skeleton className="h-4 w-4/5" />
      <Skeleton className="h-32 w-full rounded-xl" />
    </div>
  );
}
