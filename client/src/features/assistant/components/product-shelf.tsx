"use client";

import {useTranslations} from "next-intl";

import {Carousel, CarouselContent, CarouselItem, CarouselNext, CarouselPrevious} from "@/components/ui/carousel";
import {cn} from "@/lib/utils";
import type {ProductCard as Product} from "../contracts";
import {ProductCard} from "./product-card";

/** The products an answer names, side by side. */
export function ProductShelf({products, compact, onAskAbout}: {products: Product[]; compact: boolean; onAskAbout: (productName: string) => void}) {
  const t = useTranslations("assistant");
  if (products.length === 1) {
    return (
      <div className={compact ? undefined : "max-w-[360px]"}>
        <ProductCard product={products[0]} onAskAbout={onAskAbout} />
      </div>
    );
  }
  return (
    <Carousel opts={{align: "start", dragFree: true}} aria-label={t("relatedProducts")}>
      <div className="mb-2 flex items-center justify-between gap-2">
        <p className="text-xs font-semibold text-muted-foreground">
          {t("relatedProducts")} ({products.length})
        </p>
        <div className={cn("flex items-center gap-1", !compact && products.length <= 3 && "md:hidden")}>
          <CarouselPrevious aria-label={t("scrollLeft")} className="static size-8 translate-y-0 rounded-lg" />
          <CarouselNext aria-label={t("scrollRight")} className="static size-8 translate-y-0 rounded-lg" />
        </div>
      </div>
      <CarouselContent className="-ml-2.5">
        {products.map((product) => (
          <CarouselItem key={product.id} className={compact ? "flex basis-[244px] pl-2.5" : "flex basis-[272px] pl-2.5 md:basis-1/3"}>
            <ProductCard product={product} onAskAbout={onAskAbout} />
          </CarouselItem>
        ))}
      </CarouselContent>
    </Carousel>
  );
}
