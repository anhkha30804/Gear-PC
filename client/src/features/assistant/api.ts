import {aiFetch, aiStreamFetch} from "@/lib/api/client";
import {ApiClientError, normalizeMessage} from "@/lib/api/envelope";
import {STATIC_MESSAGE_KEYS, type ApiResponse} from "@/lib/api/contracts/common";
import {parseSse} from "@/lib/api/sse";
import type {ChatEvent, Conversation, Page, Turn} from "./contracts";

const CONVERSATIONS = "/conversations";
export const CONVERSATION_PAGE_SIZE = 20;

const pathOf = (conversationId: string) => `${CONVERSATIONS}/${encodeURIComponent(conversationId)}`;

export function createConversation(signal?: AbortSignal) {
  return aiFetch<Conversation>(CONVERSATIONS, {method: "POST", signal});
}

export function listConversations(page: number, signal?: AbortSignal) {
  return aiFetch<Page<Conversation>>(`${CONVERSATIONS}?page=${page}&size=${CONVERSATION_PAGE_SIZE}`, {signal});
}

export function deleteConversation(conversationId: string) {
  return aiFetch<null>(pathOf(conversationId), {method: "DELETE"});
}

/** The latest turns, oldest first, or the ones before `beforeTurnNo`. */
export function listTurns(conversationId: string, {beforeTurnNo, signal}: {beforeTurnNo?: number; signal?: AbortSignal} = {}) {
  const query = beforeTurnNo ? `?before_turn_no=${beforeTurnNo}` : "";
  return aiFetch<Page<Turn>>(`${pathOf(conversationId)}/turns${query}`, {signal});
}

/** Sends a message and yields the answer as it is written. The same `requestId` never makes a second turn. */
export async function* sendMessage(
  conversationId: string,
  {requestId, message}: {requestId: string; message: string},
  signal: AbortSignal,
): AsyncGenerator<ChatEvent> {
  const response = await aiStreamFetch(`${pathOf(conversationId)}/chat`, {
    method: "POST",
    body: JSON.stringify({request_id: requestId, message}),
    signal,
  });
  for await (const {event, data: body} of parseSse<ApiResponse<unknown>>(response.body!)) {
    switch (event) {
      case "start":
        yield {type: "start", turnNo: (body.data as {turn_no: number}).turn_no};
        break;
      case "searching":
        yield {type: "searching"};
        break;
      case "delta":
        yield {type: "delta", text: (body.data as {text: string}).text};
        break;
      case "completed":
        yield {type: "completed", turn: body.data as Turn};
        return;
      case "error":
        throw new ApiClientError(502, normalizeMessage(body.message, STATIC_MESSAGE_KEYS.AI_RUN_FAILED), body.errors);
    }
  }
}
