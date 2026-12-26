"use client";

import {IconPlus, IconTrash} from "@tabler/icons-react";
import {useInfiniteQuery} from "@tanstack/react-query";
import {useFormatter, useTranslations} from "next-intl";

import {Button} from "@/components/ui/button";
import {ConfirmAction} from "@/components/ui/confirm-action";
import {Skeleton} from "@/components/ui/skeleton";
import {cn} from "@/lib/utils";
import {listConversations} from "../api";
import {useAssistant} from "../assistant-provider";
import {conversationKeys} from "../use-chat";

/** The customer's conversations, most recently used first. `onChosen`: to close the drawer around it. */
export function ConversationList({onChosen}: {onChosen?: () => void}) {
  const t = useTranslations("assistant");
  const common = useTranslations("common");
  const format = useFormatter();
  const {chat, signedIn, setSignInOpen} = useAssistant();
  const list = useInfiniteQuery({
    queryKey: conversationKeys.all,
    queryFn: ({pageParam, signal}) => listConversations(pageParam, signal),
    initialPageParam: 0,
    getNextPageParam: (last, pages) => (last.has_more ? pages.length : undefined),
    enabled: signedIn,
    retry: false,
  });
  // A page can repeat a conversation that moved while the list was being read. One without a title has no message yet.
  const conversations = [...new Map((list.data?.pages ?? []).flatMap((page) => page.items).map((item) => [item.id, item])).values()].filter(
    (item) => item.title,
  );

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="p-3">
        <Button
          type="button"
          variant="outline"
          className="h-10 w-full justify-start gap-2 px-3"
          onClick={() => {
            chat.reset();
            onChosen?.();
          }}
        >
          <IconPlus aria-hidden="true" />
          {t("newConversation")}
        </Button>
      </div>
      <nav aria-label={t("history")} className="min-h-0 flex-1 overflow-y-auto px-3 pb-3 [scrollbar-color:var(--border)_transparent] [scrollbar-width:thin]">
        {!signedIn ? (
          <div className="space-y-3 px-3 py-2 text-sm text-muted-foreground">
            <p>{t("historySignIn")}</p>
            <Button type="button" size="lg" onClick={() => setSignInOpen(true)}>
              {t("signIn")}
            </Button>
          </div>
        ) : list.isPending ? (
          <div role="status" aria-label={common("loading")} className="space-y-2">
            {[0, 1, 2].map((row) => (
              <Skeleton key={row} className="h-12 rounded-lg" />
            ))}
          </div>
        ) : list.isError && !conversations.length ? (
          <div className="space-y-3 px-3 py-2 text-sm text-muted-foreground">
            <p>{t("historyFailed")}</p>
            <Button type="button" variant="outline" size="lg" onClick={() => void list.refetch()}>
              {common("retry")}
            </Button>
          </div>
        ) : conversations.length ? (
          <ul className="space-y-0.5">
            {conversations.map((conversation) => {
              const title = conversation.title ?? t("untitled");
              const current = conversation.id === chat.conversationId;
              return (
                <li key={conversation.id} className={cn("group flex items-center rounded-lg pr-1 transition-colors", current ? "bg-secondary" : "hover:bg-muted")}>
                  <button
                    type="button"
                    aria-current={current || undefined}
                    title={title}
                    onClick={() => {
                      if (!current) void chat.open(conversation.id);
                      onChosen?.();
                    }}
                    className="min-w-0 flex-1 cursor-pointer rounded-lg px-3 py-2 text-left outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
                  >
                    <span className={cn("block truncate text-sm", current && "font-medium")}>{title}</span>
                    <span className="block text-xs text-muted-foreground">
                      {format.dateTime(new Date(conversation.updated_at), {day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false})}
                    </span>
                  </button>
                  <ConfirmAction
                    title={t("deleteTitle")}
                    description={t("deleteDescription")}
                    confirmLabel={t("deleteConfirm")}
                    cancelLabel={t("cancel")}
                    variant="ghost"
                    size="icon"
                    ariaLabel={t("delete", {title})}
                    className="text-muted-foreground hover:text-destructive pointer-fine:opacity-0 pointer-fine:group-focus-within:opacity-100 pointer-fine:group-hover:opacity-100"
                    onConfirm={() => chat.remove(conversation.id)}
                  >
                    <IconTrash aria-hidden="true" />
                  </ConfirmAction>
                </li>
              );
            })}
          </ul>
        ) : (
          <p className="px-3 py-2 text-sm text-muted-foreground">{t("historyEmpty")}</p>
        )}
        {list.hasNextPage ? (
          <Button type="button" variant="ghost" size="lg" className="mt-2 w-full" disabled={list.isFetchingNextPage} onClick={() => void list.fetchNextPage()}>
            {t("historyMore")}
          </Button>
        ) : null}
      </nav>
    </div>
  );
}
