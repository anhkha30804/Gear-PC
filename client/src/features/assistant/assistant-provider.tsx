"use client";

import {createContext, useContext, useMemo, useState, type ReactNode} from "react";

import {useProfile} from "@/features/auth/queries";
import {ApiClientError} from "@/lib/api/envelope";
import {useChat, type Chat} from "./use-chat";

type Assistant = {
  chat: Chat;
  /** False only when it is known that nobody is signed in. */
  signedIn: boolean;
  signInOpen: boolean;
  setSignInOpen: (open: boolean) => void;
};

const AssistantContext = createContext<Assistant | null>(null);

/** Holds the one conversation that the page and the floating panel share, so that it survives navigation. */
export function AssistantProvider({children}: {children: ReactNode}) {
  const profile = useProfile();
  const isVisitor = profile.error instanceof ApiClientError && profile.error.status === 401;
  const identity = isVisitor ? null : profile.data?.accountId;
  const chat = useChat(identity);
  const [signInOpen, setSignInOpen] = useState(false);
  const value = useMemo(() => ({chat, signedIn: identity !== null, signInOpen, setSignInOpen}), [chat, identity, signInOpen]);
  return <AssistantContext value={value}>{children}</AssistantContext>;
}

export function useAssistant() {
  const assistant = useContext(AssistantContext);
  if (!assistant) throw new Error("useAssistant needs an AssistantProvider");
  return assistant;
}
