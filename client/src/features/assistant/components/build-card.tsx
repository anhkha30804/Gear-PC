"use client";

import {IconAlertTriangle, IconChevronDown, IconCircleCheck, IconCircleX} from "@tabler/icons-react";
import {useLocale, useTranslations} from "next-intl";

import {Collapsible, CollapsibleContent, CollapsibleTrigger} from "@/components/ui/collapsible";
import {useProductsByIds} from "@/features/catalog/queries";
import {Link} from "@/i18n/navigation";
import {formatMoney} from "@/lib/format";
import {cn} from "@/lib/utils";
import type {BuildCard as Build, BuildPart} from "../contracts";
import {ProductThumbnail} from "./product-thumbnail";

const VERDICTS = {
  verified: {icon: IconCircleCheck, className: "text-emerald-700"},
  needs_check: {icon: IconAlertTriangle, className: "text-amber-700"},
  incomplete: {icon: IconAlertTriangle, className: "text-amber-700"},
  incompatible: {icon: IconCircleX, className: "text-destructive"},
} as const;

const isVerdict = (value: string): value is keyof typeof VERDICTS => value in VERDICTS;
/** The backend puts the kind of finding in front, such as "UNKNOWN: ". */
const withoutStatus = (check: string) => check.replace(/^[A-Z_]+:\s*/, "");

/** One version of a build with its parts and prices, as the shop returned it. */
export function BuildCard({build, defaultOpen}: {build: Build; defaultOpen: boolean}) {
  const t = useTranslations("assistant.build");
  const locale = useLocale();
  const money = (value: number) => formatMoney(value, locale);
  const verdict = isVerdict(build.verdict) ? build.verdict : null;
  const VerdictIcon = verdict ? VERDICTS[verdict].icon : null;
  const priceChanged = build.current_total_price !== null && build.current_total_price !== build.total_price;

  return (
    <Collapsible defaultOpen={defaultOpen} className="@container overflow-hidden rounded-xl border bg-card">
      <CollapsibleTrigger className="group flex w-full cursor-pointer items-start gap-3 px-4 py-3 text-left outline-none transition-colors hover:bg-muted/50 focus-visible:ring-3 focus-visible:ring-inset focus-visible:ring-ring/50">
        <span className="min-w-0 flex-1">
          <span className="flex items-baseline gap-2">
            <span className="shrink-0 text-base font-semibold">{t("title", {version: build.version})}</span>
            <span className="min-w-0 flex-1 text-sm text-muted-foreground">
              {build.kind && t.has(`kind.${build.kind}`) ? t(`kind.${build.kind}`) : null}
            </span>
            <span className="shrink-0 text-base font-semibold tabular-nums text-primary">{money(build.total_price)}</span>
          </span>
          {verdict && VerdictIcon ? (
            <span className={cn("mt-0.5 flex items-center gap-1 text-sm", VERDICTS[verdict].className)}>
              <VerdictIcon className="size-4 shrink-0" aria-hidden="true" />
              {t(`verdict.${verdict}`)}
            </span>
          ) : null}
          {build.over_budget_by ? <span className="mt-0.5 block text-sm text-amber-700">{t("overBudget", {price: money(build.over_budget_by)})}</span> : null}
        </span>
        <IconChevronDown className="mt-1 size-4 shrink-0 text-muted-foreground transition-transform group-data-[panel-open]:rotate-180" aria-hidden="true" />
      </CollapsibleTrigger>
      <CollapsibleContent>
        <Parts parts={build.parts} />
        {priceChanged || !build.available || build.checks.length ? (
          <div className="space-y-1.5 border-t px-4 py-3 text-sm">
            {priceChanged ? <p className="font-medium">{t("today", {price: money(build.current_total_price!)})}</p> : null}
            {!build.available ? <p className="text-amber-700">{t("unavailable")}</p> : null}
            {build.checks.length ? (
              <>
                <p className="font-medium">{t("checks")}</p>
                <ul className="list-disc space-y-1 pl-5 text-muted-foreground">
                  {build.checks.map((check) => (
                    <li key={check}>{withoutStatus(check)}</li>
                  ))}
                </ul>
              </>
            ) : null}
          </div>
        ) : null}
      </CollapsibleContent>
    </Collapsible>
  );
}

/** Mounted only while the card is open, so older answers do not look their products up again. */
function Parts({parts}: {parts: BuildPart[]}) {
  const t = useTranslations("assistant.build");
  const locale = useLocale();
  const products = useProductsByIds(parts.flatMap((part) => part.product_id ?? []));

  return (
    <ul className="divide-y border-t">
      {parts.map((part) => {
        const product = products.data?.find((item) => item.id === part.product_id);
        const type = part.part_type.toLowerCase();
        const name = part.quantity > 1 ? `${part.name} × ${part.quantity}` : part.name;
        return (
          <li key={`${part.part_type}-${part.product_id ?? part.name}`} className="flex items-center gap-3 px-4 py-2">
            <ProductThumbnail src={product?.imageUrl} name={part.name} className="size-10" />
            <span className="min-w-0 flex-1 text-sm">
              <span className="block text-xs text-muted-foreground">{t.has(`part.${type}`) ? t(`part.${type}`) : part.part_type}</span>
              {product?.seoName ? (
                <Link href={`/products/${encodeURIComponent(product.seoName)}`} className="line-clamp-2 leading-snug hover:text-primary hover:underline" title={name}>
                  {name}
                </Link>
              ) : (
                <span className="line-clamp-2 leading-snug" title={name}>
                  {name}
                </span>
              )}
              {!part.available && !part.owned ? <span className="block text-xs text-amber-700">{t("gone")}</span> : null}
            </span>
            <span className={cn("shrink-0 text-right text-sm tabular-nums", part.owned ? "text-muted-foreground" : "font-medium")}>
              {part.owned ? t("owned") : formatMoney(part.unit_price * part.quantity, locale)}
            </span>
          </li>
        );
      })}
    </ul>
  );
}
