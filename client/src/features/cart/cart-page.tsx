"use client";

import {IconShoppingCart} from "@tabler/icons-react";
import {useLocale, useTranslations} from "next-intl";
import {useState} from "react";

import {Button, buttonVariants} from "@/components/ui/button";
import {Card, CardContent} from "@/components/ui/card";
import {Checkbox} from "@/components/ui/checkbox";
import {ConfirmAction} from "@/components/ui/confirm-action";
import {ErrorMessage} from "@/components/ui/error-message";
import {CartPageSkeleton} from "@/components/ui/loading-skeletons";
import {useProfile} from "@/features/auth/queries";
import {Link} from "@/i18n/navigation";
import {ApiClientError} from "@/lib/api/envelope";
import {isStaffRole} from "@/lib/auth/roles";
import {formatMoney} from "@/lib/format";
import {cn} from "@/lib/utils";

import {CART_CHECKBOX, CART_COLUMNS, CartLine} from "./cart-line";
import {useCart, useRemoveCartItems, useUpdateCartItem} from "./queries";
import {checkoutHref, isBuyable} from "./selection";

/** Nothing is ticked at first, except what the customer just chose to buy (`initialSelection`). */
export function CartPage({initialSelection = []}: {initialSelection?: string[]}) {
  const t = useTranslations("cart");
  const common = useTranslations("common");
  const locale = useLocale();
  const profile = useProfile();
  const isStaff = isStaffRole(profile.data?.role);
  const requiresLogin = profile.isError && profile.error instanceof ApiClientError && profile.error.status === 401;
  const query = useCart(profile.isSuccess && !isStaff);
  const update = useUpdateCartItem();
  const remove = useRemoveCartItems();
  const [ticked, setTicked] = useState<ReadonlySet<string>>(() => new Set(initialSelection));
  const items = query.data?.items ?? [];
  const buyable = items.filter(isBuyable);
  const selected = buyable.filter((item) => ticked.has(item.productVariantId));
  const selectedIds = selected.map((item) => item.productVariantId);
  const total = selected.reduce((sum, item) => sum + item.subtotal, 0);
  const allSelected = buyable.length > 0 && selected.length === buyable.length;

  function tick(variantIds: string[], checked: boolean) {
    setTicked((current) => {
      const next = new Set(current);
      variantIds.forEach((id) => (checked ? next.add(id) : next.delete(id)));
      return next;
    });
  }

  const selectAll = {
    checked: allSelected,
    indeterminate: selected.length > 0 && !allSelected,
    disabled: buyable.length === 0,
    onCheckedChange: (checked: boolean) => tick(buyable.map((item) => item.productVariantId), checked),
  };
  const removeSelected = (
    <ConfirmAction
      title={t("confirmRemoveSelectedTitle", {count: selected.length})}
      description={t("confirmRemoveSelectedDescription")}
      confirmLabel={t("remove")}
      cancelLabel={common("back")}
      onConfirm={() => remove.mutateAsync(selectedIds)}
      variant="ghost"
      size="sm"
      disabled={selected.length === 0}
      className="hover:text-destructive"
    >
      {t("removeSelected")}
    </ConfirmAction>
  );

  if (profile.isPending) return <CartPageSkeleton />;
  if (profile.isError && !requiresLogin)
    return (
      <section className="page-wrap py-16">
        <ErrorMessage error={profile.error} />
      </section>
    );
  if (requiresLogin)
    return (
      <section className="page-wrap py-16">
        <Card className="border-primary/20 bg-primary/[0.03]">
          <CardContent className="flex flex-col items-center justify-center p-12 text-center">
            <IconShoppingCart className="size-10 text-primary" />
            <h1 className="mt-4 text-2xl font-semibold">{t("signInRequiredTitle")}</h1>
            <p className="mt-2 max-w-lg text-sm leading-6 text-muted-foreground">{t("signInRequiredDescription")}</p>
            <Link
              href="/login?redirect=%2Fcart"
              className="mt-6 inline-flex h-10 items-center justify-center rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
            >
              {t("signIn")}
            </Link>
          </CardContent>
        </Card>
      </section>
    );
  if (isStaff)
    return (
      <section className="page-wrap py-16">
        <Card className="border-primary/20 bg-primary/[0.03]">
          <CardContent className="flex flex-col items-center justify-center p-12 text-center">
            <IconShoppingCart className="size-10 text-primary" />
            <h1 className="mt-4 text-2xl font-semibold">{t("staffTitle")}</h1>
            <p className="mt-2 max-w-lg text-sm leading-6 text-muted-foreground">{t("staffDescription")}</p>
            <Link
              href="/admin/orders"
              className="mt-6 inline-flex h-10 items-center justify-center rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
            >
              {t("openAdminOrders")}
            </Link>
          </CardContent>
        </Card>
      </section>
    );

  return (
    <div className="min-h-[70dvh] bg-muted/50">
      <section className="page-wrap max-w-[1264px] py-6 sm:py-8">
        <h1 className="mb-4 text-2xl font-semibold tracking-tight">{t("title")}</h1>
        {query.isPending ? <CartPageSkeleton /> : null}
        {query.isError ? (
          <div className="space-y-4">
            <ErrorMessage error={query.error} />
            <Button variant="outline" onClick={() => void query.refetch()}>
              {common("retry")}
            </Button>
          </div>
        ) : null}
        {query.isSuccess && items.length === 0 ? (
          <div className="flex flex-col items-center rounded-lg border bg-card px-6 py-20 text-center">
            <IconShoppingCart className="size-12 text-muted-foreground" stroke={1.5} aria-hidden="true" />
            <p className="mt-4 font-medium">{t("empty")}</p>
            <Link href="/products" className={cn(buttonVariants({size: "field"}), "mt-5")}>
              {t("browseCatalog")}
            </Link>
          </div>
        ) : null}
        {items.length > 0 ? (
          <>
            <div
              className={cn("hidden items-center gap-x-4 rounded-lg border bg-card px-6 py-4 text-center text-sm text-muted-foreground lg:grid", CART_COLUMNS)}
            >
              <Checkbox className={CART_CHECKBOX} aria-label={t("selectAll", {count: buyable.length})} {...selectAll} />
              <span className="text-left text-foreground">{t("product")}</span>
              <span>{t("unitPrice")}</span>
              <span>{t("quantity")}</span>
              <span>{t("amount")}</span>
              <span>{t("actions")}</span>
            </div>
            <div className="flex items-center justify-between rounded-lg border bg-card py-2 pr-2 pl-4 text-sm sm:pl-6 lg:hidden">
              <span>{t("lineCount", {count: items.length})}</span>
              {removeSelected}
            </div>

            <ul className="mt-3 divide-y rounded-lg border bg-card">
              {items.map((item) => (
                <CartLine
                  key={item.productVariantId}
                  item={item}
                  checked={selectedIds.includes(item.productVariantId)}
                  busy={update.isPending}
                  onCheckedChange={(checked) => tick([item.productVariantId], checked)}
                  onQuantityChange={(quantity) => update.mutate({variantId: item.productVariantId, quantity})}
                  onRemove={() => remove.mutateAsync([item.productVariantId])}
                />
              ))}
            </ul>
            <p className="mt-3 text-xs text-muted-foreground">{t("discountHint")}</p>

            <div
              role="region"
              aria-label={t("summary")}
              className="sticky bottom-0 z-30 mt-3 rounded-t-lg border bg-card px-4 py-3 shadow-[0_-4px_12px_rgb(0_0_0/0.06)] sm:px-6 lg:py-4"
            >
              {update.error ? (
                <div className="mb-3">
                  <ErrorMessage error={update.error} />
                </div>
              ) : null}
              <div className="flex items-center gap-3 sm:gap-4">
                <label className="flex shrink-0 cursor-pointer items-center gap-2 text-sm sm:gap-3">
                  <Checkbox className={CART_CHECKBOX} {...selectAll} />
                  <span className="sm:hidden">{t("all")}</span>
                  <span className="hidden sm:inline">{t("selectAll", {count: buyable.length})}</span>
                </label>
                <div className="hidden lg:block">{removeSelected}</div>
                <p className="ml-auto flex flex-col items-end text-sm whitespace-nowrap sm:flex-row sm:items-center sm:gap-2" aria-live="polite">
                  <span className="text-xs text-muted-foreground sm:hidden">{t("totalShort", {count: selected.length})}</span>
                  <span className="hidden sm:inline">{t("total", {count: selected.length})}</span>
                  <span className="text-base font-semibold text-primary tabular-nums sm:text-2xl">{formatMoney(total, locale)}</span>
                </p>
                {selected.length > 0 && !update.isPending ? (
                  <Link href={checkoutHref(selectedIds)} className={cn(buttonVariants(), "h-10 px-5 sm:px-12")}>
                    {t("buy")}
                  </Link>
                ) : (
                  <Button type="button" disabled className="h-10 px-5 sm:px-12">
                    {t("buy")}
                  </Button>
                )}
              </div>
            </div>
          </>
        ) : null}
      </section>
    </div>
  );
}
