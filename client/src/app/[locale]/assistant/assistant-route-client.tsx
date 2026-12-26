"use client";

import dynamic from "next/dynamic";

import {AssistantPageSkeleton} from "@/components/ui/loading-skeletons";

const AssistantPage = dynamic(() => import("@/features/assistant/assistant-page").then((module) => module.AssistantPage), {
  loading: () => <AssistantPageSkeleton />,
});

export function AssistantRouteClient(props: {conversationId?: string; initialText?: string; notice?: string}) {
  // Another product or build to ask about starts over, also when the page is already open.
  return <AssistantPage key={props.initialText ?? props.notice} {...props} />;
}
