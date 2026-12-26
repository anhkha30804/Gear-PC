"use client";

import {useLocale, useTranslations} from "next-intl";
import Image from "next/image";

import {Checkbox} from "@/components/ui/checkbox";
import {ConfirmAction} from "@/components/ui/confirm-action";
import {CatalogCategoryIcon} from "@/features/catalog/components/catalog-category-icon";
import {Link} from "@/i18n/navigation";
import {MAX_CART_LINE_QUANTITY} from "@/lib/api/contracts/primitives";
import {formatMoney} from "@/lib/format";
import {cn} from "@/lib/utils";

import type {CartItem} from "./models";
import {QuantityStepper} from "./quantity-stepper";
import {isBuyable} from "./selection";

/** Shared by the column titles and the lines, so that they stay aligned. */
export const CART_COLUMNS = "lg:grid-cols-[auto_minmax(0,1fr)_8rem_8rem_8rem_8rem]";

export const CART_CHECKBOX = "size-4.5 border-muted-foreground/50 bg-background";

/** From this many left on, the line says how many. */
const LOW_STOCK = 10;

export function CartLine({
  item,
  checked,
  busy,
  onCheckedChange,
  onQuantityChange,
  onRemove,
}: {
  item: CartItem;
  checked: boolean;
  busy: boolean;
  onCheckedChange: (checked: boolean) => void;
  onQuantityChange: (quantity: number) => void;
  onRemove: () => Promise<unknown>;
}) {
  const t = useTranslations("cart");
  const common = useTranslations("common");
  const locale = useLocale();
  const name = item.productName || t("unavailableItem");
  const soldOut = item.available && item.stockQuantity < 1;

  return (
    <li className={cn("grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-x-3 gap-y-3 px-4 py-5 sm:px-6 lg:gap-x-4", CART_COLUMNS)}>
      <Checkbox className={CART_CHECKBOX} aria-label={t("selectItem", {name})} checked={checked} disabled={!isBuyable(item)} onCheckedChange={onCheckedChange} />

      <div className={cn("col-span-2 flex min-w-0 items-center gap-3 lg:col-span-1", !item.available && "opacity-60")}>
        <div className="relative flex size-16 shrink-0 items-center justify-center overflow-hidden rounded-md border bg-white sm:size-20">
          {item.imageUrl ? (
            <Image src={item.imageUrl} alt="" fill sizes="80px" unoptimized className="object-contain p-1" />
          ) : (
            <CatalogCategoryIcon categoryName={item.productName || item.model} className="size-9 text-primary/35" strokeWidth={1.45} />
          )}
        </div>
        <div className="min-w-0 text-sm">
          <p className="line-clamp-2 font-medium" title={name}>
            {name}
          </p>
          {item.variantLabel ? <p className="mt-1 text-xs text-muted-foreground">{t("variant", {label: item.variantLabel})}</p> : null}
          {item.available ? null : <p className="mt-1 text-xs font-medium text-destructive">{t("unavailable")}</p>}
        </div>
      </div>

      <p className="col-start-2 text-sm tabular-nums lg:col-start-auto lg:text-center">{item.available ? formatMoney(item.price, locale) : "—"}</p>

      <div className="flex flex-col items-end gap-1 lg:items-center">
        {item.available ? (
          <>
            <QuantityStepper
              name={name}
              value={item.quantity}
              max={Math.min(item.stockQuantity, MAX_CART_LINE_QUANTITY)}
              disabled={busy || soldOut}
              onChange={onQuantityChange}
            />
            {soldOut ? (
              <p className="text-xs font-medium text-destructive">{t("soldOut")}</p>
            ) : item.quantity > item.stockQuantity ? (
              <p className="text-right text-xs font-medium text-destructive lg:text-center">{t("overStock", {count: item.stockQuantity})}</p>
            ) : item.stockQuantity <= LOW_STOCK ? (
              <p className="text-xs text-muted-foreground">{t("stock", {count: item.stockQuantity})}</p>
            ) : null}
          </>
        ) : null}
      </div>

      <p className="hidden text-center text-sm font-semibold text-primary tabular-nums lg:block">
        {item.available ? formatMoney(item.subtotal, locale) : "—"}
      </p>

      <div className="col-span-2 col-start-2 flex items-center gap-4 text-sm lg:col-span-1 lg:col-start-auto lg:flex-col lg:gap-1">
        <ConfirmAction
          title={t("confirmRemoveTitle")}
          description={t("confirmRemoveDescription")}
          confirmLabel={t("remove")}
          cancelLabel={common("back")}
          onConfirm={onRemove}
          variant="ghost"
          size="sm"
          ariaLabel={t("removeItem", {name})}
          className="-mx-2 hover:text-destructive"
        >
          {t("remove")}
        </ConfirmAction>
        {item.categoryId ? (
          <Link href={`/products?categoryId=${encodeURIComponent(item.categoryId)}`} className="text-primary hover:underline lg:text-center">
            {t("similar")}
          </Link>
        ) : null}
      </div>
    </li>
  );
}
