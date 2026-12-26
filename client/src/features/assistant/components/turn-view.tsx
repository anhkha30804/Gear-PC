"use client";

import {IconAlertCircle, IconLoader2, IconRefresh} from "@tabler/icons-react";
import {useTranslations} from "next-intl";
import {memo, type ReactNode} from "react";

import {Button} from "@/components/ui/button";
import {ApiClientError} from "@/lib/api/envelope";
import {AssistantMarkdown} from "../assistant-markdown";
import type {Turn} from "../contracts";
import type {LiveTurn} from "../use-chat";
import {BuildCard} from "./build-card";
import {OfferCard} from "./offer-card";
import {ProductCards} from "./product-cards";

/** An answered message with its cards. Memoised: typing or a streaming answer must not render every old answer again. */
export const TurnView = memo(function TurnView({turn, isLast, onSend}: {turn: Turn; isLast: boolean; onSend: (text: string) => void}) {
  const t = useTranslations("assistant");
  if (turn.status !== "completed") {
    return (
      <Exchange question={turn.user_text}>
        <div className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
          <p>{t("unanswered")}</p>
          {isLast ? (
            <Button type="button" variant="outline" size="lg" onClick={() => onSend(turn.user_text)}>
              <IconRefresh aria-hidden="true" />
              {t("sendAgain")}
            </Button>
          ) : null}
        </div>
      </Exchange>
    );
  }
  return (
    <Exchange question={turn.user_text}>
      <AssistantMarkdown products={turn.products}>{turn.assistant_text ?? ""}</AssistantMarkdown>
      {turn.products.length ? <ProductCards products={turn.products} /> : null}
      {turn.builds.map((build, index) => (
        <BuildCard key={build.version_id} build={build} defaultOpen={isLast && index === 0} />
      ))}
      {turn.offers.map((offer) => (
        <OfferCard key={offer.id} offer={offer} />
      ))}
      {isLast ? <FollowUps turn={turn} onSend={onSend} /> : null}
    </Exchange>
  );
});

/** Shortcuts for a build that was just proposed. They only write the message: the assistant answers with a card. */
function FollowUps({turn, onSend}: {turn: Turn; onSend: (text: string) => void}) {
  const t = useTranslations("assistant");
  const build = turn.builds[0];
  if (!build || turn.offers.length) return null;
  const texts = [t("followUp.cart", {version: build.version}), t("followUp.save", {version: build.version}), t("followUp.cheaper")];
  return (
    <div className="flex flex-wrap gap-2" role="group" aria-label={t("followUps")}>
      {texts.map((text) => (
        <Button key={text} type="button" variant="outline" size="lg" className="font-normal" onClick={() => onSend(text)}>
          {text}
        </Button>
      ))}
    </div>
  );
}

export function LiveTurnView({live, onRetry, onSignIn}: {live: LiveTurn; onRetry: () => void; onSignIn: () => void}) {
  const t = useTranslations("assistant");
  const errors = useTranslations("errors");
  if (live.phase === "failed") {
    const key = live.error instanceof ApiClientError ? String(live.error.messageKey) : "AI_BACKEND_UNAVAILABLE";
    const signedOut = live.error instanceof ApiClientError && live.error.status === 401;
    return (
      <Exchange question={live.text}>
        <div role="alert" className="space-y-2 text-sm">
          <p className="flex items-center gap-1.5 font-medium text-destructive">
            <IconAlertCircle className="size-4 shrink-0" aria-hidden="true" />
            {t("failed")}
          </p>
          <p className="text-muted-foreground">{errors(errors.has(key) ? key : "AI_BACKEND_UNAVAILABLE")}</p>
          <div className="flex gap-2">
            {signedOut ? (
              <Button type="button" size="lg" onClick={onSignIn}>
                {t("signIn")}
              </Button>
            ) : null}
            <Button type="button" variant="outline" size="lg" onClick={onRetry}>
              <IconRefresh aria-hidden="true" />
              {t("sendAgain")}
            </Button>
          </div>
        </div>
      </Exchange>
    );
  }
  return (
    <Exchange question={live.text}>
      {live.answer ? <AssistantMarkdown>{live.answer}</AssistantMarkdown> : null}
      {live.phase !== "answering" ? (
        <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
          <IconLoader2 className="size-4 animate-spin motion-reduce:animate-none" aria-hidden="true" />
          {t(live.phase)}
        </p>
      ) : null}
    </Exchange>
  );
}

function Exchange({question, children}: {question: string; children: ReactNode}) {
  const t = useTranslations("assistant");
  return (
    <div data-turn className="space-y-4">
      <div className="ml-auto w-fit max-w-[85%] rounded-2xl bg-secondary px-4 py-2.5 text-[0.9375rem] leading-relaxed text-secondary-foreground">
        <span className="sr-only">{t("you")}: </span>
        <p className="whitespace-pre-wrap [overflow-wrap:anywhere]">{question}</p>
      </div>
      <div className="min-w-0 space-y-3">
        <span className="sr-only">{t("assistant")}: </span>
        {children}
      </div>
    </div>
  );
}
