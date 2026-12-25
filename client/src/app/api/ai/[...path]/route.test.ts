// @vitest-environment node
import {afterEach, describe, expect, it, vi} from "vitest";

import {POST} from "./route";

afterEach(() => vi.unstubAllGlobals());

describe("AI route handler with AI features off", () => {
  it("answers 503 without contacting an upstream", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    const response = await POST(new Request("http://localhost/api/ai/compatibility/check", {method: "POST"}), {
      params: Promise.resolve({path: ["compatibility", "check"]}),
    });

    expect(response.status).toBe(503);
    expect(await response.json()).toMatchObject({data: null, errors: [{code: "AI_DISABLED"}]});
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
