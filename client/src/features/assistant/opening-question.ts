import {z} from "zod";

import {selectionSchema} from "@/features/pc-builder/contracts";
import {getServerEnv} from "@/lib/config/env";

const REQUEST_TIMEOUT_MS = 10_000;
const productIdsSchema = z.array(z.uuid()).min(1).max(5);

async function fromCatalog<T>(path: string): Promise<T> {
  const response = await fetch(`${getServerEnv().BACKEND_API_URL}/catalog-service${path}`, {
    headers: {Accept: "application/json"},
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    cache: "no-store",
  });
  if (!response.ok) throw new Error(`UPSTREAM_${response.status}`);
  return ((await response.json()) as {data: T}).data;
}

const productName = async (id: string) => (await fromCatalog<{name: string}>(`/products/${id}`)).name;

/** The names of the products in a link such as `?productIds=a,b`. Only the ids come from the address, never the names. */
export async function namesOfProducts(ids: string): Promise<string[]> {
  const parsed = productIdsSchema.parse([...new Set(ids.split(",").filter(Boolean))]);
  return Promise.all(parsed.map(productName));
}

/** The parts of a build handed over by the PC builder, such as "CPU: Ryzen 5 7600". */
export async function partsOfBuild(build: string): Promise<string[]> {
  const chosen = Object.entries(selectionSchema.parse(JSON.parse(build))).filter(([, id]) => id);
  if (!chosen.length) throw new Error("EMPTY_BUILD");
  return Promise.all(
    chosen.map(async ([slot, id]) => {
      const variant = await fromCatalog<{productId: string}>(`/product-variants/${z.uuid().parse(id)}`);
      return `${slot}: ${await productName(variant.productId)}`;
    }),
  );
}
