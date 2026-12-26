import {Bot} from "lucide-react";
import type {ReactNode} from "react";

/** The bar over the chat, on the page and in the floating panel. */
export function ChatHeader({title, children}: {title: ReactNode; children: ReactNode}) {
  return (
    <header className="shrink-0 border-b border-border/60 bg-background/80">
      <div className="mx-auto flex h-14 w-full max-w-4xl items-center gap-2.5 px-4 sm:px-6">
        <span className="flex size-8 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-primary ring-1 ring-primary/15">
          <Bot className="size-4.5" aria-hidden="true" />
        </span>
        <div className="flex min-w-0 flex-1 items-center gap-2">{title}</div>
        <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">{children}</div>
      </div>
    </header>
  );
}
