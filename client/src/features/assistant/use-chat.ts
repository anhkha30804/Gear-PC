"use client";

import {useQueryClient} from "@tanstack/react-query";
import {useCallback, useEffect, useMemo, useRef, useState} from "react";

import {STATIC_MESSAGE_KEYS} from "@/lib/api/contracts/common";
import {ApiClientError} from "@/lib/api/envelope";
import {storeConversationId, storedConversationId} from "./active-conversation";
import {createConversation, deleteConversation, listTurns, sendMessage} from "./api";
import type {Turn} from "./contracts";

export const conversationKeys = {all: ["assistant", "conversations"] as const};

const POLL_INTERVAL_MS = 1_500;
/** A little more than the assistant itself allows for one answer. */
const POLL_TIMEOUT_MS = 60_000;

/** The message being answered. It becomes a turn once the answer is saved. */
export type LiveTurn = {
  requestId: string;
  text: string;
  answer: string;
  phase: "thinking" | "searching" | "answering" | "recovering" | "failed";
  error?: unknown;
};

const isStatus = (error: unknown, status: number) => error instanceof ApiClientError && error.status === status;

function pause(ms: number, signal: AbortSignal) {
  return new Promise<void>((resolve) => {
    const done = () => {
      clearTimeout(timer);
      signal.removeEventListener("abort", done);
      resolve();
    };
    const timer = setTimeout(done, ms);
    signal.addEventListener("abort", done);
  });
}

/** Waits for a turn that is answered without this page listening: the assistant finishes it either way. */
async function waitForTurn(conversationId: string, turnNo: number, signal: AbortSignal): Promise<Turn | undefined> {
  const deadline = Date.now() + POLL_TIMEOUT_MS;
  let lastError: unknown = new ApiClientError(504, STATIC_MESSAGE_KEYS.AI_BACKEND_UNAVAILABLE);
  while (Date.now() < deadline) {
    await pause(POLL_INTERVAL_MS, signal);
    if (signal.aborted) return undefined;
    try {
      const turn = (await listTurns(conversationId, {signal})).items.find((item) => item.turn_no === turnNo);
      if (turn?.status === "completed") return turn;
      if (turn?.status === "failed") throw new ApiClientError(502, STATIC_MESSAGE_KEYS.AI_RUN_FAILED);
    } catch (error) {
      if (signal.aborted) return undefined;
      if (error instanceof ApiClientError && [401, 404, 502].includes(error.status)) throw error;
      lastError = error;
    }
  }
  throw lastError;
}

/**
 * One conversation with the assistant. `identity` is the signed-in account: undefined while unknown, null for a
 * visitor. Another account, or none, never sees the conversation of the one before.
 */
export function useChat(identity: string | null | undefined) {
  const queryClient = useQueryClient();
  const [conversationId, setConversationId] = useState<string>();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [hasOlder, setHasOlder] = useState(false);
  const [live, setLive] = useState<LiveTurn | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState<unknown>(null);
  const work = useRef<AbortController | null>(null);

  const begin = useCallback(() => {
    work.current?.abort();
    const controller = new AbortController();
    work.current = controller;
    return controller.signal;
  }, []);

  const reset = useCallback(() => {
    work.current?.abort();
    storeConversationId();
    setConversationId(undefined);
    setTurns([]);
    setHasOlder(false);
    setLive(null);
    setLoading(false);
    setLoadError(null);
  }, []);

  const settle = useCallback(
    (turn: Turn) => {
      setTurns((current) => [...current.filter((item) => item.id !== turn.id), turn]);
      setLive(null);
      void queryClient.invalidateQueries({queryKey: conversationKeys.all});
    },
    [queryClient],
  );

  const deliver = useCallback(
    async (requestId: string, text: string) => {
      const signal = begin();
      setLive({requestId, text, answer: "", phase: "thinking"});
      try {
        let id = conversationId;
        if (!id) {
          id = (await createConversation(signal)).id;
          if (signal.aborted) return;
          setConversationId(id);
          storeConversationId(id);
        }
        const turn = await answer(id, requestId, text, signal, setLive);
        if (turn && !signal.aborted) settle(turn);
      } catch (error) {
        if (signal.aborted) return;
        setLive((current) => (current ? {...current, answer: "", phase: "failed", error} : current));
      }
    },
    [begin, conversationId, settle],
  );

  const open = useCallback(
    async (id: string) => {
      const signal = begin();
      setConversationId(id);
      storeConversationId(id);
      setTurns([]);
      setHasOlder(false);
      setLive(null);
      setLoading(true);
      setLoadError(null);
      try {
        const page = await listTurns(id, {signal});
        if (signal.aborted) return;
        const last = page.items.at(-1);
        const running = last?.status === "running" ? last : undefined;
        setTurns(page.items.filter((turn) => turn !== running));
        setHasOlder(page.has_more);
        setLoading(false);
        if (!running) return;
        setLive({requestId: crypto.randomUUID(), text: running.user_text, answer: "", phase: "recovering"});
        try {
          const turn = await waitForTurn(id, running.turn_no, signal);
          if (turn) settle(turn);
        } catch (error) {
          if (!signal.aborted) setLive((current) => (current ? {...current, phase: "failed", error} : current));
        }
      } catch (error) {
        if (signal.aborted) return;
        // Deleted, or of another account: start over instead of showing an error.
        if (isStatus(error, 404)) return reset();
        setLoading(false);
        setLoadError(error);
      }
    },
    [begin, reset, settle],
  );

  /** Goes back to the conversation of this tab after a reload. */
  const resume = useCallback(() => {
    const stored = storedConversationId();
    if (stored && !conversationId && !live) void open(stored);
  }, [conversationId, live, open]);

  const loadOlder = useCallback(async () => {
    const first = turns[0];
    if (!conversationId || !first) return;
    const page = await listTurns(conversationId, {beforeTurnNo: first.turn_no});
    setTurns((current) => (current[0]?.id === first.id ? [...page.items, ...current] : current));
    setHasOlder(page.has_more);
  }, [conversationId, turns]);

  const remove = useCallback(
    async (id: string) => {
      await deleteConversation(id);
      if (id === conversationId) reset();
      await queryClient.invalidateQueries({queryKey: conversationKeys.all});
    },
    [conversationId, queryClient, reset],
  );

  const busy = live !== null && live.phase !== "failed";
  const send = useCallback((text: string) => deliver(crypto.randomUUID(), text), [deliver]);
  const retry = useCallback(() => {
    if (live?.phase === "failed") void deliver(live.requestId, live.text);
  }, [deliver, live]);

  // Leaving only stops listening. The answer is still written and found on the next visit.
  useEffect(() => () => work.current?.abort(), []);

  const lastIdentity = useRef(identity);
  useEffect(() => {
    if (identity === undefined) return;
    if (lastIdentity.current && lastIdentity.current !== identity) {
      reset();
      queryClient.removeQueries({queryKey: conversationKeys.all});
    }
    lastIdentity.current = identity;
  }, [identity, queryClient, reset]);

  return useMemo(
    () => ({conversationId, turns, hasOlder, live, busy, loading, loadError, send, retry, open, resume, reset, loadOlder, remove}),
    [conversationId, turns, hasOlder, live, busy, loading, loadError, send, retry, open, resume, reset, loadOlder, remove],
  );
}

export type Chat = ReturnType<typeof useChat>;

/** Follows the stream to the saved turn. A connection lost after the start is not a failed answer. */
async function answer(
  conversationId: string,
  requestId: string,
  message: string,
  signal: AbortSignal,
  setLive: (update: (current: LiveTurn | null) => LiveTurn | null) => void,
): Promise<Turn | undefined> {
  const patch = (change: (current: LiveTurn) => Partial<LiveTurn>) => setLive((current) => (current ? {...current, ...change(current)} : current));
  let turnNo: number | undefined;
  try {
    for await (const event of sendMessage(conversationId, {requestId, message}, signal)) {
      if (signal.aborted) return undefined;
      if (event.type === "completed") return event.turn;
      if (event.type === "start") turnNo = event.turnNo;
      else if (event.type === "searching") patch(() => ({phase: "searching", answer: ""}));
      else patch((current) => ({phase: "answering", answer: current.answer + event.text}));
    }
  } catch (error) {
    if (signal.aborted) return undefined;
    // An ApiClientError is the assistant's own refusal; anything else is the connection.
    if (turnNo === undefined || error instanceof ApiClientError) throw error;
  }
  if (turnNo === undefined) throw new ApiClientError(502, STATIC_MESSAGE_KEYS.AI_BACKEND_UNAVAILABLE);
  patch(() => ({phase: "recovering", answer: ""}));
  return waitForTurn(conversationId, turnNo, signal);
}
