"use client";

import {History, Plus, Sparkles, X} from "lucide-react";
import {useTranslations} from "next-intl";
import {useEffect, useRef, useState} from "react";

import {Badge} from "@/components/ui/badge";
import {Button} from "@/components/ui/button";
import {DialogClose, DialogContent, DialogRoot, DialogTitle, DialogTrigger} from "@/components/ui/dialog";
import {showConversationInUrl} from "./active-conversation";
import {useAssistant} from "./assistant-provider";
import {ChatHeader} from "./components/chat-header";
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
    <section className="flex min-h-0 min-w-0 flex-1 flex-col">
      <ChatHeader
        title={
          <>
            <h1 className="truncate text-sm font-semibold tracking-tight sm:text-base">{t("chatTitle")}</h1>
            <Badge variant="outline" className="hidden border-primary/25 bg-primary/5 text-primary sm:inline-flex">
              <Sparkles aria-hidden="true" />
              {t("catalogGrounded")}
            </Badge>
          </>
        }
      >
        <DialogRoot open={historyOpen} onOpenChange={setHistoryOpen}>
          <DialogTrigger render={<Button type="button" variant="outline" size="lg" className="max-sm:size-9 max-sm:p-0" aria-label={t("history")} />}>
            <History aria-hidden="true" />
            <span className="hidden sm:inline">{t("historyShort")}</span>
          </DialogTrigger>
          <DialogContent className="top-0 left-0 flex h-dvh w-[min(20rem,88vw)] translate-none flex-col rounded-none border-0 border-r">
            <div className="flex h-14 shrink-0 items-center justify-between border-b pr-2 pl-4">
              <DialogTitle className="text-sm">{t("history")}</DialogTitle>
              <DialogClose render={<Button type="button" variant="ghost" className="size-10" aria-label={common("close")} />}>
                <X className="size-5" aria-hidden="true" />
              </DialogClose>
            </div>
            <div className="min-h-0 flex-1">
              <ConversationList onChosen={() => setHistoryOpen(false)} />
            </div>
          </DialogContent>
        </DialogRoot>
        <Button type="button" variant="outline" size="lg" className="max-sm:size-9 max-sm:p-0" aria-label={t("newConversation")} onClick={chat.reset}>
          <Plus aria-hidden="true" />
          <span className="hidden sm:inline">{t("newConversation")}</span>
        </Button>
      </ChatHeader>
      <ChatView initialText={initialText} notice={notice} />
    </section>
  );
}
