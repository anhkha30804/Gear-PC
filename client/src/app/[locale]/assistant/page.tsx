import type {Metadata} from "next";
import {getTranslations} from "next-intl/server";

import {CONVERSATION_ID_PARAM} from "@/features/assistant/active-conversation";
import {namesOfProducts, partsOfBuild} from "@/features/assistant/opening-question";

import {AssistantRouteClient} from "./assistant-route-client";

type Props = {params: Promise<{locale: string}>; searchParams: Promise<Record<string, string | string[] | undefined>>};

export async function generateMetadata({params}: Props): Promise<Metadata> {
  const t = await getTranslations({locale: (await params).locale, namespace: "assistant"});
  return {title: t("title")};
}

export default async function AssistantRoute({params, searchParams}: Props) {
  const {locale} = await params;
  const query = await searchParams;
  const t = await getTranslations({locale, namespace: "assistant"});
  const productIds = query.productIds ?? query.productId;
  const conversationId = query[CONVERSATION_ID_PARAM];

  let initialText: string | undefined;
  let notice: string | undefined;
  if (query.build) {
    try {
      initialText = t("askBuild", {parts: (await partsOfBuild(String(query.build))).join("; ")});
    } catch {
      notice = t("invalidBuild");
    }
  } else if (productIds) {
    try {
      const names = await namesOfProducts(String(productIds));
      initialText = names.length > 1 ? t("askCompare", {names: names.join("; ")}) : t("askProduct", {name: names[0]});
    } catch {
      notice = t("invalidProducts");
    }
  }

  return <AssistantRouteClient conversationId={typeof conversationId === "string" ? conversationId : undefined} initialText={initialText} notice={notice} />;
}
