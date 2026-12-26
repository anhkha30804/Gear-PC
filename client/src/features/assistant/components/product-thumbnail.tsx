"use client";

import Image from "next/image";
import {useState} from "react";

import {CatalogCategoryIcon} from "@/features/catalog/components/catalog-category-icon";
import {cn} from "@/lib/utils";

/** A decorative product image: the name always stands next to it. */
export function ProductThumbnail({src, name, className}: {src?: string | null; name: string; className?: string}) {
  const [failed, setFailed] = useState(false);
  return (
    <span className={cn("relative flex shrink-0 items-center justify-center overflow-hidden rounded-lg border bg-white text-muted-foreground", className)}>
      {src && !failed ? (
        <Image src={src} alt="" fill sizes="64px" unoptimized onError={() => setFailed(true)} className="object-contain p-1" />
      ) : (
        <CatalogCategoryIcon categoryName={name} className="size-5" strokeWidth={1.5} />
      )}
    </span>
  );
}
