import type {CartItem} from "./models";

/** A line the customer can order now. The others stay in the list, but cannot be ticked. */
export const isBuyable = (item: CartItem) => item.available && item.quantity <= item.stockQuantity;

const withIds = (path: string, variantIds: string[]) => (variantIds.length ? `${path}?items=${variantIds.join(",")}` : path);

/** The cart with these lines already ticked. */
export const cartHref = (variantIds: string[] = []) => withIds("/cart", variantIds);

/** Checkout of these lines only. */
export const checkoutHref = (variantIds: string[] = []) => withIds("/checkout", variantIds);

/** Reads back what the two links above wrote. */
export const variantIdsOf = (param: string | string[] | undefined) => String(param ?? "").split(",").filter(Boolean);
