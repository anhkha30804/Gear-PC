import {QueryClient, QueryClientProvider} from "@tanstack/react-query";
import {cleanup, render, screen} from "@testing-library/react";
import {afterEach, describe, expect, it, vi} from "vitest";

import {BuilderPage} from "./builder-page";

const CPU_ID = "11111111-1111-4111-8111-111111111111";
const PRODUCT_ID = "22222222-2222-4222-8222-222222222222";

vi.mock("@/lib/config/features", () => ({AI_FEATURES_ENABLED: false, BUILDER_SUGGESTIONS_ENABLED: false}));
vi.mock("next-intl", () => ({useLocale: () => "vi"}));
vi.mock("@/i18n/navigation", () => ({
  Link: ({children, href}: {children: React.ReactNode; href: string}) => <a href={href}>{children}</a>,
}));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("PC builder without AI", () => {
  it("prices a build without calling the AI service or claiming the parts fit", async () => {
    const respond = (data: unknown) => Response.json({data, message: "SUCCESS", errors: []});
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/product-variants/")) return respond({id: CPU_ID, productId: PRODUCT_ID, price: 5_000_000, quantity: 3, sku: "R5"});
      if (url.includes(`/products/${PRODUCT_ID}`)) {
        return respond({
          id: PRODUCT_ID,
          name: "AMD Ryzen 5 7600",
          variants: [{id: CPU_ID, sku: "R5", price: 5_000_000, quantity: 3, status: "ACTIVE"}],
        });
      }
      return respond([]);
    });
    vi.stubGlobal("fetch", fetchMock);

    render(
      <QueryClientProvider client={new QueryClient({defaultOptions: {queries: {retry: false}}})}>
        <BuilderPage initialSelection={{CPU: CPU_ID}} />
      </QueryClientProvider>,
    );

    expect((await screen.findAllByText(/AMD Ryzen 5 7600/)).length).toBeGreaterThan(0);
    expect(screen.getByText(/Kiểm tra tương thích tự động đang tạm ngưng/)).toBeInTheDocument();
    expect(screen.queryByText(/Tương thích 100%/)).not.toBeInTheDocument();
    expect(screen.queryByText("Hỏi AI về cấu hình này")).not.toBeInTheDocument();
    expect(screen.queryByText("AI tự tối ưu")).not.toBeInTheDocument();
    expect(fetchMock.mock.calls.map(([input]) => String(input)).filter((url) => url.includes("/api/ai"))).toEqual([]);
  });
});
