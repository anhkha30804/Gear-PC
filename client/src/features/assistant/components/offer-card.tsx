"use client";

import {IconBookmark, IconCircleCheck, IconShoppingCart, type Icon} from "@tabler/icons-react";
import {useMutation} from "@tanstack/react-query";
import {useLocale, useTranslations} from "next-intl";

import {Button, buttonVariants} from "@/components/ui/button";
import {ErrorMessage} from "@/components/ui/error-message";
import {useAddAllToCart} from "@/features/cart/queries";
import {cartHref} from "@/features/cart/selection";
import {Link} from "@/i18n/navigation";
import {formatMoney} from "@/lib/format";
import type {Offer} from "../contracts";
import {saveBuild} from "../save-build";

const LISTED_AT_FIRST = 3;

/** What the assistant may only offer. Nothing is saved or added before the customer presses the button. */
export function OfferCard({offer}: {offer: Offer}) {
  return offer.action === "save_build" ? <SaveOffer offer={offer} /> : <CartOffer offer={offer} />;
}

function SaveOffer({offer}: {offer: Offer}) {
  const t = useTranslations("assistant.offer");
  const save = useMutation({mutationFn: saveBuild});
  const version = offer.version ?? 1;

  return (
    <Shell icon={IconBookmark} title={offer.name ? t("saveNamed", {version, name: offer.name}) : t("saveTitle", {version})} total={offer.total_price} error={save.error}>
      {save.isSuccess ? (
        <Done>{t("saved")}</Done>
      ) : (
        <Button
          type="button"
          size="field"
          disabled={save.isPending || !offer.build_id || !offer.version_id}
          onClick={() => save.mutate({buildId: offer.build_id!, versionId: offer.version_id!, name: offer.name ?? null})}
        >
          <IconBookmark aria-hidden="true" />
          {save.isPending ? t("working") : t("save")}
        </Button>
      )}
    </Shell>
  );
}

function CartOffer({offer}: {offer: Offer}) {
  const t = useTranslations("assistant.offer");
  const locale = useLocale();
  const add = useAddAllToCart();
  const {items = [], owned = []} = offer;
  // The shop adds a card once. Pressed again after a reload, it answers with the cart as it is now.
  const inCart = add.isSuccess && items.every((item) => add.data.items.some((line) => line.productVariantId === item.variant_id));

  const list = (
    <ul className="space-y-1.5 text-sm">
      {items.map((item) => (
        <li key={item.variant_id} className="flex gap-3">
          <span className="min-w-0 flex-1">{item.quantity > 1 ? `${item.name} × ${item.quantity}` : item.name}</span>
          <span className="shrink-0 tabular-nums text-muted-foreground">{formatMoney(item.unit_price * item.quantity, locale)}</span>
        </li>
      ))}
    </ul>
  );

  return (
    <Shell
      icon={IconShoppingCart}
      title={offer.version ? t("cartBuild", {version: offer.version}) : t("cartTitle", {count: items.length})}
      total={offer.total_price}
      error={add.error}
      details={
        <>
          {items.length > LISTED_AT_FIRST ? (
            <details>
              <summary className="w-fit cursor-pointer text-sm font-medium text-primary">{t("items", {count: items.length})}</summary>
              <div className="mt-2">{list}</div>
            </details>
          ) : (
            list
          )}
          {owned.length ? <p className="text-sm text-muted-foreground">{t("owned", {names: owned.join(", ")})}</p> : null}
          {offer.verdict && offer.verdict !== "verified" ? <p className="text-sm text-amber-700">{t("needsCheck")}</p> : null}
        </>
      }
    >
      {add.isSuccess ? (
        <>
          {inCart ? <Done>{t("added")}</Done> : <p className="text-sm text-muted-foreground">{t("usedBefore")}</p>}
          <Link href={cartHref(items.map((item) => item.variant_id))} className={buttonVariants({variant: "outline", size: "field"})}>
            {t("viewCart")}
          </Link>
        </>
      ) : (
        <Button
          type="button"
          size="field"
          disabled={add.isPending || !items.length}
          onClick={() =>
            add.mutate({
              idempotencyKey: offer.id,
              expectedTotal: offer.total_price,
              items: items.map((item) => ({productVariantId: item.variant_id, quantity: item.quantity})),
            })
          }
        >
          <IconShoppingCart aria-hidden="true" />
          {add.isPending ? t("working") : t("addToCart")}
        </Button>
      )}
    </Shell>
  );
}

function Shell({icon: Icon, title, total, error, details, children}: {icon: Icon; title: string; total: number; error: unknown; details?: React.ReactNode; children: React.ReactNode}) {
  const locale = useLocale();
  return (
    <section aria-label={title} className="overflow-hidden rounded-2xl border border-primary/25 bg-card shadow-xs">
      <div className="flex items-center gap-2.5 border-b border-border/60 bg-primary/[0.04] px-4 py-3">
        <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary/12 text-primary">
          <Icon className="size-4" aria-hidden="true" />
        </span>
        <h3 className="min-w-0 flex-1 text-sm font-semibold [overflow-wrap:anywhere]">{title}</h3>
        <p className="shrink-0 text-base font-bold tabular-nums text-primary">{formatMoney(total, locale)}</p>
      </div>
      {details ? <div className="space-y-3 px-4 py-3">{details}</div> : null}
      <div className="space-y-3 border-t border-border/60 bg-muted/20 px-4 py-2.5">
        {error ? <ErrorMessage error={error} /> : null}
        <div className="flex flex-wrap items-center justify-end gap-3">{children}</div>
      </div>
    </section>
  );
}

function Done({children}: {children: React.ReactNode}) {
  return (
    <p role="status" className="flex items-center gap-1.5 text-sm font-medium text-emerald-700">
      <IconCircleCheck className="size-4 shrink-0" aria-hidden="true" />
      {children}
    </p>
  );
}
