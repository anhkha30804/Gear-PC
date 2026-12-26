import type {Metadata} from "next";

import {variantIdsOf} from "@/features/cart/selection";

import {CheckoutRouteClient} from "../customer-route-client";

export const metadata: Metadata = {title: "Checkout"};

export default async function CheckoutRoute({searchParams}: {searchParams: Promise<{items?: string | string[]}>}) {
  const {items} = await searchParams;
  // The key starts the page afresh for another selection.
  return <CheckoutRouteClient key={String(items)} selection={variantIdsOf(items)} />;
}
