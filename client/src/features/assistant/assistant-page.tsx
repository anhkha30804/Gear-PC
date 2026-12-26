"use client";

import {IconHistory, IconPlus, IconX} from "@tabler/icons-react";
import {useTranslations} from "next-intl";
import {useEffect, useRef, useState} from "react";

import {Button} from "@/components/ui/button";
import {DialogClose, DialogContent, DialogRoot, DialogTitle, DialogTrigger} from "@/components/ui/dialog";
import {showConversationInUrl} from "./active-conversation";
import {useAssistant} from "./assistant-provider";
import {ChatView} from "./components/chat-view";
import {ConversationList} from "./components/conversation-list";

/** `initialText` starts a new conversation, for example with the products the customer came from. */
export function AssistantPage({conversationId, initialText, notice}: {conversationId?: string; initialText?: string; notice?: string}) {
  const t = useTranslations("assistant");
  const common = useTranslations("common");
  const {chat} = useAssistant();
  const [historyOpen, setHistoryOpen] = useState(false);
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (initialText || notice) chat.reset();
    else if (conversationId && conversationId !== chat.conversationId) void chat.open(conversationId);
    else chat.resume();
  }, [chat, conversationId, initialText, notice]);

  const shownId = chat.conversationId;
  const urlReady = useRef(false);
  useEffect(() => {
    // The first run still sees the state from before the effect above.
    if (urlReady.current || shownId) showConversationInUrl(shownId);
    urlReady.current = true;
  }, [shownId]);

  return (
    <div className="flex min-h-0 w-full flex-1">
      <aside className="hidden w-72 shrink-0 border-r bg-muted/30 lg:block">
        <ConversationList />
      </aside>
      <section className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-12 shrink-0 items-center gap-1 border-b px-2 lg:sr-only">
          <DialogRoot open={historyOpen} onOpenChange={setHistoryOpen}>
            <DialogTrigger render={<Button type="button" variant="ghost" className="size-10" aria-label={t("history")} />}>
              <IconHistory className="size-5" aria-hidden="true" />
            </DialogTrigger>
            <DialogContent className="top-0 left-0 flex h-dvh w-[min(20rem,88vw)] translate-none flex-col rounded-none border-0 border-r">
              <div className="flex h-14 shrink-0 items-center justify-between border-b pr-2 pl-4">
                <DialogTitle className="text-sm">{t("history")}</DialogTitle>
                <DialogClose render={<Button type="button" variant="ghost" className="size-10" aria-label={common("close")} />}>
                  <IconX className="size-5" aria-hidden="true" />
                </DialogClose>
              </div>
              <div className="min-h-0 flex-1">
                <ConversationList onChosen={() => setHistoryOpen(false)} />
              </div>
            </DialogContent>
          </DialogRoot>
          <h1 className="flex-1 text-center text-sm font-semibold">{t("title")}</h1>
          <Button type="button" variant="ghost" className="size-10" aria-label={t("newConversation")} onClick={chat.reset}>
            <IconPlus className="size-5" aria-hidden="true" />
          </Button>
        </header>
        <ChatView initialText={initialText} notice={notice} />
      </section>
    </div>
  );
}
