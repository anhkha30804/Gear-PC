import {afterEach, expect, it, vi} from "vitest";

import {handleBffRequest} from "./proxy";

vi.mock("next/headers", () => ({cookies: async () => ({get: () => undefined})}));

afterEach(() => vi.unstubAllGlobals());

function remove(service: "backend" | "ai", upstream: Response) {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(upstream));
  return handleBffRequest(new Request("http://localhost/api", {method: "DELETE"}), service, ["things", "1"]);
}

it.each([
  ["backend", undefined],
  ["ai", {"content-type": "application/json"}],
] as const)("answers a delete without content from %s with a success envelope", async (service, headers) => {
  const response = await remove(service, new Response(null, {status: 204, headers}));

  expect(response.status).toBe(200);
  expect(await response.json()).toEqual({data: null, message: "SUCCESS", errors: []});
});

it("still passes a refused delete on", async () => {
  const refusal = {data: null, message: "NOT_FOUND", errors: []};
  const response = await remove("backend", Response.json(refusal, {status: 404}));

  expect(response.status).toBe(404);
  expect(await response.json()).toMatchObject({message: "NOT_FOUND"});
});

it("says the AI is unavailable when the gateway cannot reach the agent", async () => {
  const failure = {data: null, message: "INTERNAL_ERROR", errors: []};
  const response = await remove("ai", Response.json(failure, {status: 500}));

  expect(await response.json()).toMatchObject({message: "AI_BACKEND_UNAVAILABLE"});
});
