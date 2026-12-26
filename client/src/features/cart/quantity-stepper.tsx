"use client";

import {IconMinus, IconPlus} from "@tabler/icons-react";
import {useTranslations} from "next-intl";
import {useState} from "react";

const BUTTON = "flex w-8 items-center justify-center text-foreground transition hover:bg-muted disabled:pointer-events-none disabled:text-muted-foreground/50";

/** The typed number is sent on Enter or when the field is left, not on every key. */
export function QuantityStepper({
  name,
  value,
  max,
  disabled,
  onChange,
}: {
  name: string;
  value: number;
  max: number;
  disabled: boolean;
  onChange: (quantity: number) => void;
}) {
  const t = useTranslations("cart");
  const [typed, setTyped] = useState<string>();

  function change(quantity: number) {
    const allowed = Math.max(1, Math.min(quantity, max));
    if (allowed !== value) onChange(allowed);
  }

  function commit() {
    if (typed === undefined) return;
    setTyped(undefined);
    if (Number(typed) >= 1) change(Number(typed));
  }

  return (
    <div role="group" aria-label={`${t("quantity")}: ${name}`} className="flex h-8 w-fit overflow-hidden rounded-md border bg-background">
      <button type="button" aria-label={t("decreaseQuantity")} disabled={disabled || value <= 1} onClick={() => change(value - 1)} className={BUTTON}>
        <IconMinus className="size-3.5" aria-hidden="true" />
      </button>
      <input
        aria-label={t("quantity")}
        inputMode="numeric"
        disabled={disabled}
        value={typed ?? value}
        onChange={(event) => setTyped(event.target.value.replace(/\D/g, "").slice(0, 4))}
        onBlur={commit}
        onKeyDown={(event) => {
          if (event.key === "Enter") commit();
        }}
        className="w-12 border-x bg-transparent text-center text-sm tabular-nums outline-none focus:bg-primary/5 disabled:text-muted-foreground"
      />
      <button type="button" aria-label={t("increaseQuantity")} disabled={disabled || value >= max} onClick={() => change(value + 1)} className={BUTTON}>
        <IconPlus className="size-3.5" aria-hidden="true" />
      </button>
    </div>
  );
}
