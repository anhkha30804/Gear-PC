import {Bot} from "lucide-react";
import {useTranslations} from "next-intl";
import type {ReactNode} from "react";

/** One question with everything that answers it. `children`: the cards under the answer. */
export function Exchange({question, answer, writing = false, children}: {question: string; answer: ReactNode; writing?: boolean; children?: ReactNode}) {
  const t = useTranslations("assistant");
  return (
    <div data-turn className="flex flex-col gap-3">
      <div className="w-fit max-w-[90%] self-end rounded-2xl rounded-tr-sm border border-primary/15 bg-secondary px-4 py-2.5 text-sm leading-6 shadow-2xs sm:max-w-[78%]">
        <p className="mb-0.5 text-[0.65rem] font-semibold tracking-wider text-primary/80 uppercase">{t("you")}</p>
        <p className="[overflow-wrap:anywhere] whitespace-pre-wrap">{question}</p>
      </div>
      <div className="rounded-2xl border border-border/60 bg-card/85 px-4 py-3.5 shadow-2xs">
        <div className="mb-2 flex items-center gap-2 text-[0.68rem] font-semibold tracking-[0.14em] text-muted-foreground uppercase">
          <span className="flex size-5 items-center justify-center rounded-md bg-primary/10 text-primary">
            <Bot className="size-3.5" aria-hidden="true" />
          </span>
          {t("assistant")}
          {writing ? <span className="size-1.5 animate-pulse rounded-full bg-primary motion-reduce:animate-none" /> : null}
        </div>
        {answer}
      </div>
      {children}
    </div>
  );
}
