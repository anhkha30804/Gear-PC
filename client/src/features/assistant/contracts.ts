import type {AiSchema} from "@/lib/api/generated/types";

export type Conversation = AiSchema["ConversationView"];
export type Turn = AiSchema["TurnView"];
export type ProductCard = AiSchema["ProductCard"];
export type BuildCard = AiSchema["BuildCard"];
export type BuildPart = AiSchema["BuildPart"];
export type Offer = AiSchema["Offer"];
export type Page<T> = {items: T[]; has_more: boolean};

/** The events of one answer. `searching` voids the text streamed so far: the answer starts after the last one. */
export type ChatEvent =
  | {type: "start"; turnNo: number}
  | {type: "searching"}
  | {type: "delta"; text: string}
  | {type: "completed"; turn: Turn};

export const MAX_MESSAGE_CHARS = 4_000;
