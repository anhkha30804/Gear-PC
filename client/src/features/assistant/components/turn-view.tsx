"use client";

import {CircleAlert, RotateCcw} from "lucide-react";
import {useTranslations} from "next-intl";
import {memo} from "react";

import {Button} from "@/components/ui/button";
import {STATIC_MESSAGE_KEYS} from "@/lib/api/contracts/common";
import {ApiClientError} from "@/lib/api/envelope";
import {AssistantMarkdown} from "../assistant-markdown";
import type {Turn} from "../contracts";
import type {LiveTurn} from "../use-chat";
import {Activity} from "./activity";
import {BuildCard} from "./build-card";
import {Exchange} from "./message-bubbles";
import {OfferCard} from "./offer-card";
import {ProductShelf} from "./product-shelf";

type TurnViewProps = {
  turn: Turn;
  isLast: boolean;
  compact: boolean;
  onSend: (text: string) => void;
  /** Puts a question about this product in the box, for the customer to finish. */
  onAskAbout: (productName: string) => void;
};

/** An answered message with its cards. Memoised: typing or a streaming answer must not render every old answer again. */
export const TurnView = memo(function TurnView({turn, isLast, compact, onSend, onAskAbout}: TurnViewProps) {
  const t = useTranslations("assistant");
  if (turn.status !== "completed") {
    return (
      <Exchange
        question={turn.user_text}
        answer={
          <div className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
            <p>{t("unanswered")}</p>
            {isLast ? (
              <Button type="button" variant="outline" onClick={() => onSend(turn.user_text)}>
                <RotateCcw aria-hidden="true" />
                {t("sendAgain")}
              </Button>
            ) : null}
          </div>
        }
      />
    );
  }
  return (
    <Exchange question={turn.user_text} answer={<AssistantMarkdown products={turn.products}>{turn.assistant_text ?? ""}</AssistantMarkdown>}>
      {turn.builds.map((build, index) => (
        // With an offer card below, a second cart button here could add the same build twice.
        <BuildCard key={build.version_id} build={build} defaultOpen={isLast && index === 0} actions={!turn.offers.length} />
      ))}
      {turn.products.length ? <ProductShelf products={turn.products} compact={compact} onAskAbout={onAskAbout} /> : null}
      {turn.offers.map((offer) => (
        <OfferCard key={offer.id} offer={offer} />
      ))}
      {isLast && turn.builds.length && !turn.offers.length ? <FollowUps version={turn.builds[0].version} onSend={onSend} /> : null}
    </Exchange>
  );
});

function FollowUps({version, onSend}: {version: number; onSend: (text: string) => void}) {
  const t = useTranslations("assistant");
  return (
    <div role="group" aria-label={t("followUps")} className="flex flex-wrap gap-2">
      {[t("followUp.why", {version}), t("followUp.cheaper")].map((text) => (
        <button
          key={text}
          type="button"
          onClick={() => onSend(text)}
          className="min-h-9 cursor-pointer rounded-full border border-primary/25 bg-primary/5 px-3.5 py-1.5 text-xs font-medium transition hover:border-primary/50 hover:bg-primary/10 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
        >
          {text}
        </button>
      ))}
    </div>
  );
}

export function LiveTurnView({live, onRetry, onSignIn}: {live: LiveTurn; onRetry: () => void; onSignIn: () => void}) {
  if (live.phase === "failed") return <Exchange question={live.text} answer={<Failure error={live.error} onRetry={onRetry} onSignIn={onSignIn} />} />;
  return (
    <Exchange
      question={live.text}
      writing
      answer={
        <>
          {live.phase === "answering" ? null : <Activity phase={live.phase} />}
          {live.answer ? <AssistantMarkdown>{live.answer}</AssistantMarkdown> : null}
        </>
      }
    />
  );
}

/** How long the customer has to wait, in the largest unit that fits, rounded up. */
function waitOf(error: unknown) {
  const detail = error instanceof ApiClientError ? error.errors.find(({field}) => field === "retry_after_seconds") : undefined;
  const seconds = Number(detail?.message);
  if (!(seconds > 0)) return undefined;
  if (seconds <= 60) return {unit: "seconds", count: seconds} as const;
  if (seconds <= 3600) return {unit: "minutes", count: Math.ceil(seconds / 60)} as const;
  return {unit: "hours", count: Math.ceil(seconds / 3600)} as const;
}

function Failure({error, onRetry, onSignIn}: {error: unknown; onRetry: () => void; onSignIn: () => void}) {
  const t = useTranslations("assistant");
  const errors = useTranslations("errors");
  const key = error instanceof ApiClientError ? String(error.messageKey) : "AI_BACKEND_UNAVAILABLE";
  const signedOut = error instanceof ApiClientError && error.status === 401;
  const limited = key === STATIC_MESSAGE_KEYS.AI_RATE_LIMITED;
  const wait = limited ? waitOf(error) : undefined;
  return (
    <div role="alert" className="space-y-2 rounded-xl border border-destructive/20 bg-destructive/5 p-3 text-sm">
      <p className="flex items-center gap-2 font-medium text-destructive">
        <CircleAlert className="size-4 shrink-0" aria-hidden="true" />
        {t(limited ? "limited" : "failed")}
      </p>
      <p className="text-muted-foreground">{wait ? t(`limitedWait.${wait.unit}`, {count: wait.count}) : errors(errors.has(key) ? key : "AI_BACKEND_UNAVAILABLE")}</p>
      <div className="flex flex-wrap gap-2">
        {signedOut ? (
          <Button type="button" onClick={onSignIn}>
            {t("signIn")}
          </Button>
        ) : null}
        <Button type="button" variant={signedOut ? "outline" : "default"} onClick={onRetry}>
          <RotateCcw aria-hidden="true" />
          {t("sendAgain")}
        </Button>
      </div>
    </div>
  );
}
