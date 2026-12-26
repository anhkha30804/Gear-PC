export const CONVERSATION_ID_PARAM = "conversationId";
const STORAGE_KEY = "gearpc:active-conversation-id";

/** The conversation to come back to after a reload of this tab. */
export function storedConversationId(): string | undefined {
  try {
    return window.sessionStorage.getItem(STORAGE_KEY) ?? undefined;
  } catch {
    return undefined;
  }
}

export function storeConversationId(conversationId?: string) {
  try {
    if (conversationId) window.sessionStorage.setItem(STORAGE_KEY, conversationId);
    else window.sessionStorage.removeItem(STORAGE_KEY);
  } catch {
    // Storage can be blocked; the chat works without it.
  }
}

/** Shows the open conversation in the address, without the parameters that only started it. */
export function showConversationInUrl(conversationId?: string) {
  const url = new URL(window.location.href);
  for (const key of ["build", "productId", "productIds", CONVERSATION_ID_PARAM]) url.searchParams.delete(key);
  if (conversationId) url.searchParams.set(CONVERSATION_ID_PARAM, conversationId);
  window.history.replaceState(window.history.state, "", url);
}
