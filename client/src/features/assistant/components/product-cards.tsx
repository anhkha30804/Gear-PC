"use client";

import {useLocale, useTranslations} from "next-intl";
import {useState} from "react";

import {Button} from "@/components/ui/button";
import {Link} from "@/i18n/navigation";
import {formatMoney} from "@/lib/format";
import {cn} from "@/lib/utils";
import type {ProductCard} from "../contracts";
import {ProductThumbnail} from "./product-thumbnail";

const SHOWN_AT_FIRST = 4;

/** The products an answer names, each linking to its page. */
export function ProductCards({products}: {products: ProductCard[]}) {
  const t = useTranslations("assistant.product");
  const locale = useLocale();
  const [all, setAll] = useState(false);
  const shown = all ? products : products.slice(0, SHOWN_AT_FIRST);

  function price({price_from: from, price_to: to}: ProductCard) {
    if (from === null) return t("noPrice");
    return to !== null && to > from ? t("from", {price: formatMoney(from, locale)}) : formatMoney(from, locale);
  }

  return (
    <div className="@container space-y-2">
      <ul className="grid gap-2 @lg:grid-cols-2">
        {shown.map((product) => (
          <li key={product.id} className="min-w-0">
            <Link
              href={`/products/${encodeURIComponent(product.slug)}`}
              className="flex h-full items-center gap-3 rounded-xl border bg-card p-2.5 outline-none transition-colors hover:border-primary/40 hover:bg-muted/50 focus-visible:ring-3 focus-visible:ring-ring/50"
            >
              <ProductThumbnail src={product.image_url} name={product.name} className="size-14" />
              <span className="min-w-0 flex-1">
                <span className="line-clamp-2 text-sm font-medium leading-snug" title={product.name}>
                  {product.name}
                </span>
                <span className="mt-1 flex flex-wrap items-baseline gap-x-2 text-sm">
                  <span className="font-semibold tabular-nums text-primary">{price(product)}</span>
                  <span className={cn("text-xs", product.in_stock ? "text-emerald-700" : "text-muted-foreground")}>
                    {product.in_stock ? t("inStock") : t("outOfStock")}
                  </span>
                </span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
      {shown.length < products.length ? (
        <Button type="button" variant="outline" size="lg" onClick={() => setAll(true)}>
          {t("more", {count: products.length - shown.length})}
        </Button>
      ) : null}
    </div>
  );
}
