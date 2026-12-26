import {z} from "zod";

import {MAX_CART_LINE_QUANTITY, positiveQuantity, uuid} from "@/lib/api/contracts/primitives";

export const addToCartRequestSchema = z
  .object({
    productVariantId: uuid,
    quantity: positiveQuantity.max(MAX_CART_LINE_QUANTITY),
  })
  .strict();

export const updateCartItemRequestSchema = z
  .object({
    quantity: positiveQuantity.max(MAX_CART_LINE_QUANTITY),
  })
  .strict();

export type AddToCartRequest = z.infer<typeof addToCartRequestSchema>;
export type UpdateCartItemRequest = z.infer<typeof updateCartItemRequestSchema>;

/** Several items the customer confirmed together: all are added, once per key, and only at the total they saw. */
export type AddAllToCartRequest = {
  idempotencyKey: string;
  expectedTotal: number;
  items: AddToCartRequest[];
};
