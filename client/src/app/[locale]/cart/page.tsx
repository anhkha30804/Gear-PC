import type {Metadata} from "next";

import {variantIdsOf} from "@/features/cart/selection";

import {CartRouteClient} from "../customer-route-client";

export const metadata: Metadata = {title: "Cart"};

export default async function CartRoute({searchParams}: {searchParams: Promise<{items?: string | string[]}>}) {
  const {items} = await searchParams;
  // The key starts the page afresh for another selection.
  return <CartRouteClient key={String(items)} initialSelection={variantIdsOf(items)} />;
}
