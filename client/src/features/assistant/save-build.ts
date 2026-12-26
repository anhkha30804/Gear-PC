import {backendFetch} from "@/lib/api/client";

/** Keeps one version of a build for the customer. Saving it again changes nothing. */
export function saveBuild({buildId, versionId, name}: {buildId: string; versionId: string; name: string | null}) {
  return backendFetch<unknown>(`/catalog-service/pc-builds/${encodeURIComponent(buildId)}/saved`, {
    method: "PUT",
    body: JSON.stringify({versionId, name}),
  });
}
