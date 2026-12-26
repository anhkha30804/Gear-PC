import {QueryClient, QueryClientProvider} from "@tanstack/react-query";
import {cleanup, render, screen, waitFor, within} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {NextIntlClientProvider} from "next-intl";
import type {ReactNode} from "react";
import {afterEach, beforeEach, describe, expect, it, vi} from "vitest";

import {authKeys} from "@/features/auth/queries";
import messages from "@/i18n/messages/vi.json";

import {CartPage} from "./cart-page";

vi.mock("@/i18n/navigation", () => ({
  Link: ({children, href}: {children: ReactNode; href: string}) => <a href={href}>{children}</a>,
}));

const line = (id: string, extra = {}) => ({
  productVariantId: id,
  productId: `p-${id}`,
  categoryId: "c1",
  productName: `Product ${id}`,
  price: 1_000_000,
  quantity: 1,
  subtotal: 1_000_000,
  stockQuantity: 50,
  available: true,
  ...extra,
});
let lines: ReturnType<typeof line>[];
let calls: {method: string; path: string; body?: unknown}[];

beforeEach(() => {
  lines = [
    line("a"),
    line("b", {quantity: 2, subtotal: 2_000_000}),
    line("short", {quantity: 5, subtotal: 5_000_000, stockQuantity: 3}),
    line("gone", {available: false, price: null, subtotal: 0}),
  ];
  calls = [];
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    const path = url.replace("/api/backend/order-service", "");
    const method = init?.method ?? "GET";
    calls.push({method, path, body: init?.body ? JSON.parse(String(init.body)) : undefined});
    if (method === "DELETE") {
      const removed = new URL(url, "http://shop").searchParams.get("variantIds")!.split(",");
      lines = lines.filter((item) => !removed.includes(item.productVariantId));
    }
    return Response.json({data: {id: "cart", items: lines, totalItems: 0, subtotalAmount: 0}, message: "SUCCESS", errors: []});
  });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function open(initialSelection?: string[]) {
  const client = new QueryClient({defaultOptions: {queries: {retry: false, staleTime: Infinity}}});
  client.setQueryData(authKeys.profile, {accountId: "me", role: "CUSTOMER"});
  render(
    <QueryClientProvider client={client}>
      <NextIntlClientProvider locale="vi" messages={messages} timeZone="Asia/Ho_Chi_Minh">
        <CartPage initialSelection={initialSelection} />
      </NextIntlClientProvider>
    </QueryClientProvider>,
  );
  await screen.findByText("Product a");
}
const box = (name: string) => screen.getByRole("checkbox", {name: `Chọn ${name}`});
const bar = () => within(screen.getByRole("region", {name: messages.cart.summary}));

describe("cart page", () => {
  it("counts only the ticked lines and sends only them to checkout", async () => {
    await open();
    expect(bar().getByRole("button", {name: "Mua hàng"})).toHaveProperty("disabled", true);

    await userEvent.click(box("Product b"));

    expect(bar().getByText("Tổng cộng (1 sản phẩm):")).toBeTruthy();
    expect(bar().getByText(/2\.000\.000/)).toBeTruthy();
    expect(bar().getByRole("link", {name: "Mua hàng"}).getAttribute("href")).toBe("/checkout?items=b");
  });

  it("selects every line that can be bought, and none that cannot", async () => {
    await open();

    await userEvent.click(bar().getByRole("checkbox"));

    expect(bar().getByRole("link", {name: "Mua hàng"}).getAttribute("href")).toBe("/checkout?items=a,b");
    expect(box("Product short").getAttribute("aria-disabled")).toBe("true");
    expect(box("Product gone").getAttribute("aria-disabled")).toBe("true");
    expect(screen.getByText("Chỉ còn 3, hãy giảm số lượng")).toBeTruthy();

    await userEvent.click(bar().getByRole("checkbox"));
    expect(bar().getByText("Tổng cộng (0 sản phẩm):")).toBeTruthy();
  });

  it("starts with what the customer just chose to buy", async () => {
    await open(["a"]);

    expect(box("Product a").getAttribute("aria-checked")).toBe("true");
    expect(bar().getByRole("checkbox").getAttribute("aria-checked")).toBe("mixed");
  });

  it("removes the ticked lines in one request, after a confirmation", async () => {
    await open(["a", "b"]);

    await userEvent.click(bar().getByRole("button", {name: "Xóa mục đã chọn"}));
    const dialog = screen.getByRole("alertdialog");
    expect(within(dialog).getByText("Xóa 2 sản phẩm khỏi giỏ?")).toBeTruthy();
    await userEvent.click(within(dialog).getByRole("button", {name: "Xóa"}));

    await waitFor(() => expect(screen.queryByText("Product a")).toBeNull());
    expect(calls.filter((call) => call.method === "DELETE").map((call) => call.path)).toEqual(["/cart/items?variantIds=a,b"]);
    expect(bar().getByText("Tổng cộng (0 sản phẩm):")).toBeTruthy();
  });

  it("sends a typed quantity once, limited to the stock", async () => {
    lines = [line("00000000-0000-4000-8000-000000000001", {productName: "Product a"})];
    await open();

    const input = screen.getByRole("textbox", {name: "Số lượng"});
    await userEvent.clear(input);
    await userEvent.type(input, "120{Enter}");

    await waitFor(() => expect(calls.filter((call) => call.method === "PUT").map((call) => call.body)).toEqual([{quantity: 50}]));
  });
});
