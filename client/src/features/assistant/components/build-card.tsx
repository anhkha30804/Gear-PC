"use client";

import {Tabs} from "@base-ui/react/tabs";
import {IconAlertTriangle, IconArrowUpRight, IconBookmark, IconChevronDown, IconCircleCheck, IconCircleX, IconCpu, IconLoader2, IconShieldCheck, IconShoppingCart} from "@tabler/icons-react";
import {useMutation} from "@tanstack/react-query";
import {useLocale, useTranslations} from "next-intl";
import {useState} from "react";

import {Button, buttonVariants} from "@/components/ui/button";
import {Collapsible, CollapsibleContent, CollapsibleTrigger} from "@/components/ui/collapsible";
import {ErrorMessage} from "@/components/ui/error-message";
import {useAddAllToCart} from "@/features/cart/queries";
import {cartHref} from "@/features/cart/selection";
import {useProductsByIds} from "@/features/catalog/queries";
import {slots, type Selection} from "@/features/pc-builder/contracts";
import {Link} from "@/i18n/navigation";
import {formatMoney} from "@/lib/format";
import {cn} from "@/lib/utils";
import type {BuildCard as Build, BuildPart} from "../contracts";
import {saveBuild} from "../save-build";
import {ProductQuickView} from "./product-quick-view";
import {ProductThumbnail} from "./product-thumbnail";

const VERDICTS = {
  verified: {icon: IconShieldCheck, className: "border-emerald-500/40 bg-emerald-50 text-emerald-700"},
  needs_check: {icon: IconAlertTriangle, className: "border-amber-500/40 bg-amber-50 text-amber-800"},
  incomplete: {icon: IconAlertTriangle, className: "border-amber-500/40 bg-amber-50 text-amber-800"},
  incompatible: {icon: IconCircleX, className: "border-destructive/30 bg-destructive/5 text-destructive"},
} as const;

const isVerdict = (value: string): value is keyof typeof VERDICTS => value in VERDICTS;
/** The backend puts the kind of finding in front, such as "UNKNOWN: ". */
const withoutStatus = (check: string) => check.replace(/^[A-Z_]+:\s*/, "");
const priceToday = (part: BuildPart) => part.current_unit_price ?? part.unit_price;

/** The builds of one answer: a single card, with a tab for each when there are several to compare. `actions`: whether they can be saved and bought from here. */
export function BuildCards({builds, defaultOpen, actions}: {builds: Build[]; defaultOpen: boolean; actions: boolean}) {
  const t = useTranslations("assistant.build");
  const locale = useLocale();
  const kindOf = useBuildKind();
  const [open, setOpen] = useState(defaultOpen);
  const [selected, setSelected] = useState(builds[0]?.version_id);
  // What was looked at stays mounted: coming back to a build must not forget that it was saved or added.
  const [visited, setVisited] = useState(() => new Set([selected]));
  const frame = "@container overflow-hidden rounded-2xl border border-primary/25 bg-card shadow-sm";

  if (builds.length < 2) {
    return builds.map((build) => (
      <div key={build.version_id} className={frame}>
        <BuildDetails build={build} open={open} onOpenChange={setOpen} actions={actions} />
      </div>
    ));
  }
  return (
    <Tabs.Root
      value={selected}
      onValueChange={(value: string) => {
        setSelected(value);
        setVisited((before) => new Set(before).add(value));
        setOpen(true);
      }}
      className={frame}
    >
      <Tabs.List activateOnFocus aria-label={t("choose")} className="flex overflow-x-auto overflow-y-hidden border-b bg-primary/5">
        {builds.map((build) => (
          <Tabs.Tab
            key={build.version_id}
            value={build.version_id}
            className="flex min-w-24 flex-1 cursor-pointer flex-col items-start gap-0.5 border-b-2 border-transparent px-3 py-2.5 text-left outline-none transition-colors not-first:border-l not-first:border-l-border hover:bg-primary/5 focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:ring-inset data-active:border-b-primary data-active:bg-card @md:px-4"
          >
            <span className="text-sm font-bold">{t("title", {version: build.version})}</span>
            <span className="text-xs text-muted-foreground">{kindOf(build)}</span>
            <span className={cn("mt-auto text-sm font-bold whitespace-nowrap tabular-nums @md:text-base", build.version_id === selected ? "text-primary" : "text-foreground/70")}>{formatMoney(build.total_price, locale)}</span>
          </Tabs.Tab>
        ))}
      </Tabs.List>
      {builds.map((build) => (
        <Tabs.Panel key={build.version_id} value={build.version_id} keepMounted className="outline-none">
          {visited.has(build.version_id) ? <BuildDetails build={build} open={open} onOpenChange={setOpen} actions={actions} tabbed /> : null}
        </Tabs.Panel>
      ))}
    </Tabs.Root>
  );
}

function useBuildKind() {
  const t = useTranslations("assistant.build");
  return (build: Build) => (build.kind && t.has(`kind.${build.kind}`) ? t(`kind.${build.kind}`) : null);
}

/** One version of a build with its parts and prices, as the shop returned it. `tabbed`: its name and price are on the tab above. */
function BuildDetails({build, open, onOpenChange, actions, tabbed = false}: {build: Build; open: boolean; onOpenChange: (open: boolean) => void; actions: boolean; tabbed?: boolean}) {
  const t = useTranslations("assistant.build");
  const locale = useLocale();
  const money = (value: number) => formatMoney(value, locale);
  const [opened, setOpened] = useState(open);
  if (open && !opened) setOpened(true);
  const verdict = isVerdict(build.verdict) ? build.verdict : null;
  const VerdictIcon = verdict ? VERDICTS[verdict].icon : null;
  const priceChanged = build.current_total_price !== null && build.current_total_price !== build.total_price;
  const kind = useBuildKind()(build);

  return (
    <Collapsible open={open} onOpenChange={onOpenChange}>
      <CollapsibleTrigger
        aria-label={tabbed ? t("details", {version: build.version}) : undefined}
        className={cn(
          "group flex w-full cursor-pointer items-center gap-3 px-4 text-left outline-none focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:ring-inset",
          tabbed ? "py-2.5" : "bg-linear-to-r from-primary/10 via-primary/5 to-transparent py-3.5",
        )}
      >
        {tabbed ? null : (
          <span className="hidden size-9 shrink-0 items-center justify-center rounded-xl bg-primary text-primary-foreground @sm:flex">
            <IconCpu className="size-5" aria-hidden="true" />
          </span>
        )}
        {/* On a phone the price goes under the name instead of squeezing it. */}
        <span className="flex min-w-0 flex-1 flex-wrap items-center justify-between gap-x-3 gap-y-1.5">
          <span className="min-w-0">
            {tabbed ? null : (
              <span className="mb-1.5 block text-base leading-tight font-bold">
                {t("title", {version: build.version})}
                {kind ? <span className="text-sm font-medium text-muted-foreground"> · {kind}</span> : null}
              </span>
            )}
            {verdict && VerdictIcon ? (
              <span className={cn("inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium whitespace-nowrap", VERDICTS[verdict].className)}>
                <VerdictIcon className="size-3.5 shrink-0" aria-hidden="true" />
                {t(`verdict.${verdict}`)}
              </span>
            ) : null}
          </span>
          <span className="@md:text-right">
            {tabbed ? null : <span className="block text-base font-bold tracking-tight text-primary tabular-nums @md:text-lg">{money(build.total_price)}</span>}
            {build.over_budget_by ? <span className="block text-xs text-amber-800">{t("overBudget", {price: money(build.over_budget_by)})}</span> : null}
          </span>
        </span>
        <IconChevronDown className="size-4 shrink-0 text-muted-foreground transition-transform group-data-[panel-open]:rotate-180" aria-hidden="true" />
      </CollapsibleTrigger>
      <CollapsibleContent keepMounted={opened}>
        <Parts parts={build.parts} />
        {priceChanged || !build.available || build.checks.length ? (
          <div className="space-y-1.5 border-t px-4 py-3 text-sm">
            {priceChanged ? <p className="font-medium">{t("today", {price: money(build.current_total_price!)})}</p> : null}
            {!build.available ? <p className="text-amber-800">{t("unavailable")}</p> : null}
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
        {actions ? <Actions build={build} /> : null}
      </CollapsibleContent>
    </Collapsible>
  );
}

/** Mounted once the card is opened, so older answers do not look their products up again. */
function Parts({parts}: {parts: BuildPart[]}) {
  const t = useTranslations("assistant.build");
  const locale = useLocale();
  const products = useProductsByIds(parts.flatMap((part) => part.product_id ?? []));
  const [viewing, setViewing] = useState<string>();
  const label = "px-4 py-2.5 text-xs font-semibold text-muted-foreground";

  return (
    <>
      <table className="w-full border-t text-sm">
        <thead className="bg-muted/60">
          <tr>
            <th scope="col" className={cn(label, "hidden text-left @lg:table-cell")}>{t("colPart")}</th>
            <th scope="col" className={cn(label, "text-left")}>{t("colProduct")}</th>
            <th scope="col" className={cn(label, "text-right")}>{t("colPrice")}</th>
          </tr>
        </thead>
        <tbody className="divide-y">
          {parts.map((part) => {
            const type = part.part_type.toLowerCase();
            const typeName = t.has(`part.${type}`) ? t(`part.${type}`) : part.part_type;
            const name = part.quantity > 1 ? `${part.name} × ${part.quantity}` : part.name;
            return (
              <tr key={`${part.part_type}-${part.product_id ?? part.name}`} className="transition-colors hover:bg-muted/40">
                <td className="hidden px-4 py-2.5 text-xs font-semibold whitespace-nowrap text-muted-foreground @lg:table-cell">{typeName}</td>
                <td className="px-4 py-2.5">
                  <div className="flex items-center gap-3">
                    <ProductThumbnail src={products.data?.find((item) => item.id === part.product_id)?.imageUrl} name={part.name} className="size-10" />
                    <div className="min-w-0">
                      <p className="text-xs text-muted-foreground @lg:hidden">{typeName}</p>
                      {part.product_id ? (
                        <button type="button" title={name} onClick={() => setViewing(part.product_id!)} className="line-clamp-2 cursor-pointer text-left leading-snug font-medium hover:text-primary hover:underline">
                          {name}
                        </button>
                      ) : (
                        <p className="line-clamp-2 leading-snug font-medium" title={name}>
                          {name}
                        </p>
                      )}
                      {!part.available && !part.owned ? <p className="text-xs text-amber-800">{t("gone")}</p> : null}
                    </div>
                  </div>
                </td>
                <td className={cn("px-4 py-2.5 text-right whitespace-nowrap tabular-nums", part.owned ? "text-muted-foreground" : "font-semibold text-primary")}>
                  {part.owned ? t("owned") : formatMoney(part.unit_price * part.quantity, locale)}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {viewing ? <ProductQuickView productId={viewing} onClose={() => setViewing(undefined)} /> : null}
    </>
  );
}

/** Each does its work on the customer's click, at the prices shown on the card. */
function Actions({build}: {build: Build}) {
  const t = useTranslations("assistant.build");
  const save = useMutation({mutationFn: saveBuild});
  const add = useAddAllToCart();
  // The same key for every press on this card: a repeated press after a lost answer adds once.
  const [idempotencyKey] = useState(() => crypto.randomUUID());
  const toBuy = build.parts.filter((part) => part.variant_id && !part.owned);
  const selection: Selection = {};
  for (const part of build.parts) {
    const slot = slots.find((name) => name === part.part_type.toUpperCase());
    if (slot && part.variant_id) selection[slot] = part.variant_id;
  }

  return (
    <div className="space-y-3 border-t bg-primary/[0.04] px-4 py-3">
      {save.error || add.error ? <ErrorMessage error={save.error ?? add.error} /> : null}
      <div className="flex flex-col gap-2 @lg:flex-row @lg:items-center @lg:justify-end">
        <Link href={`/build-pc?build=${encodeURIComponent(JSON.stringify(selection))}`} className={cn(buttonVariants({variant: "ghost", size: "field"}), "text-muted-foreground @lg:mr-auto @lg:-ml-3")}>
          {t("openBuilder")}
          <IconArrowUpRight aria-hidden="true" />
        </Link>
        {save.isSuccess ? (
          <p role="status" className="flex h-10 items-center justify-center gap-1.5 px-2 text-sm font-medium text-emerald-700">
            <IconCircleCheck className="size-4" aria-hidden="true" />
            {t("saved")}
          </p>
        ) : (
          <Button type="button" variant="outline" size="field" disabled={save.isPending} onClick={() => save.mutate({buildId: build.build_id, versionId: build.version_id, name: null})}>
            <IconBookmark aria-hidden="true" />
            {t("save")}
          </Button>
        )}
        {add.isSuccess ? (
          <Link href={cartHref(toBuy.map((part) => part.variant_id!))} className={buttonVariants({size: "field"})}>
            <IconCircleCheck aria-hidden="true" />
            {t("viewCart")}
          </Link>
        ) : (
          <Button
            type="button"
            size="field"
            disabled={add.isPending || !build.available || !toBuy.length}
            onClick={() =>
              add.mutate({
                idempotencyKey,
                expectedTotal: toBuy.reduce((sum, part) => sum + priceToday(part) * part.quantity, 0),
                items: toBuy.map((part) => ({productVariantId: part.variant_id!, quantity: part.quantity})),
              })
            }
          >
            {add.isPending ? <IconLoader2 className="animate-spin" aria-hidden="true" /> : <IconShoppingCart aria-hidden="true" />}
            {t("addAll")}
          </Button>
        )}
      </div>
    </div>
  );
}
