"use client";

import {IconArrowUpRight, IconCheck, IconEye, IconLoader2, IconShoppingCart, IconSparkles} from "@tabler/icons-react";
import {useMutation} from "@tanstack/react-query";
import {useLocale, useTranslations} from "next-intl";
import {useState} from "react";

import {Button, buttonVariants} from "@/components/ui/button";
import {useAddToCart} from "@/features/cart/queries";
import {getProductBySlug} from "@/features/catalog/api";
import {Link} from "@/i18n/navigation";
import {ResourceStatus} from "@/lib/domain/catalog-enums";
import {formatMoney} from "@/lib/format";
import {cn} from "@/lib/utils";
import type {ProductCard as Product} from "../contracts";
import {ProductQuickView} from "./product-quick-view";
import {ProductThumbnail} from "./product-thumbnail";

export function ProductCard({product, onAskAbout}: {product: Product; onAskAbout: (productName: string) => void}) {
  const t = useTranslations("assistant.product");
  const catalog = useTranslations("catalog");
  const locale = useLocale();
  const addToCart = useAddToCart();
  const [viewing, setViewing] = useState(false);
  const {price_from: from, price_to: to} = product;

  const add = useMutation({
    mutationFn: async () => {
      const {variants = []} = await getProductBySlug(product.slug);
      const active = variants.filter((variant) => !variant.status || variant.status === ResourceStatus.Active);
      if (active.length !== 1 || active[0].quantity < 1) return false;
      await addToCart.mutateAsync({productVariantId: active[0].id, quantity: 1});
      return true;
    },
    // With several versions, or after an error, the customer goes on in the larger view.
    onSuccess: (added) => setViewing(!added),
    onError: () => setViewing(true),
  });

  return (
    <article className="group flex w-full min-w-0 flex-col justify-between overflow-hidden rounded-2xl border border-border/80 bg-card shadow-xs transition hover:border-primary/35 hover:shadow-md">
      <div className="flex gap-3 p-3.5">
        <ProductThumbnail src={product.image_url} name={product.name} className="size-16 rounded-xl" />
        <div className="min-w-0 flex-1">
          <p className="line-clamp-2 text-sm leading-snug font-semibold" title={product.name}>
            {product.name}
          </p>
          <p className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-0.5">
            <span className="text-sm font-bold tracking-tight text-primary tabular-nums">
              {from === null ? t("noPrice") : to !== null && to > from ? t("from", {price: formatMoney(from, locale)}) : formatMoney(from, locale)}
            </span>
            <span className={cn("text-xs font-medium", product.in_stock ? "text-emerald-700" : "text-muted-foreground")}>
              {product.in_stock ? t("inStock") : t("outOfStock")}
            </span>
          </p>
        </div>
      </div>

      <div className="flex items-center gap-1.5 border-t border-border/60 bg-muted/15 p-2.5">
        <Button type="button" onClick={() => add.mutate()} disabled={add.isPending || !product.in_stock} className="min-w-0 flex-1 text-xs font-semibold">
          {add.isPending ? (
            <IconLoader2 className="animate-spin" aria-hidden="true" />
          ) : add.data ? (
            <IconCheck aria-hidden="true" />
          ) : (
            <IconShoppingCart aria-hidden="true" />
          )}
          <span aria-live="polite">{add.data ? t("added") : catalog("quickAdd")}</span>
        </Button>
        <Button type="button" variant="outline" size="icon" onClick={() => setViewing(true)} aria-label={t("quickView", {name: product.name})} title={catalog("productDetails")}>
          <IconEye aria-hidden="true" />
        </Button>
        <Link
          href={`/products/${encodeURIComponent(product.slug)}`}
          aria-label={t("open", {name: product.name})}
          title={t("openShort")}
          className={cn(buttonVariants({variant: "outline", size: "icon"}))}
        >
          <IconArrowUpRight aria-hidden="true" />
        </Link>
        <Button type="button" variant="ghost" size="icon" onClick={() => onAskAbout(product.name)} aria-label={t("ask", {name: product.name})} title={t("askShort")} className="text-primary hover:bg-primary/10">
          <IconSparkles aria-hidden="true" />
        </Button>
      </div>
      {viewing ? <ProductQuickView slug={product.slug} onClose={() => setViewing(false)} /> : null}
    </article>
  );
}
