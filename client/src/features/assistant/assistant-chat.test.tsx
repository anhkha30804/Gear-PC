import {QueryClient, QueryClientProvider} from "@tanstack/react-query";
import {cleanup, render, screen, waitFor, within} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {NextIntlClientProvider} from "next-intl";
import type {ReactNode} from "react";
import {afterEach, beforeEach, expect, it, vi} from "vitest";

import {authKeys} from "@/features/auth/queries";
import messages from "@/i18n/messages/vi.json";
import {AssistantPage} from "./assistant-page";
import {AssistantProvider} from "./assistant-provider";
import {SignInDialog} from "./components/sign-in-dialog";
import type {BuildCard, Offer, Turn} from "./contracts";

vi.mock("@/i18n/navigation", () => ({
  Link: ({children, href, className, ...rest}: {children: ReactNode; href: string; className?: string; "aria-label"?: string}) => (
    <a href={href} className={className} {...rest}>
      {children}
    </a>
  ),
  useRouter: () => ({push: vi.fn(), refresh: vi.fn()}),
}));
vi.mock("@/features/auth/login-form", () => ({LoginForm: () => <p>login form</p>}));

const CONVERSATION = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const SAVED_CONVERSATION = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const VARIANT = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";

const turn = (extra: Partial<Turn> = {}): Turn => ({
  id: "t1",
  turn_no: 1,
  status: "completed",
  user_text: "Ráp PC",
  assistant_text: "Đây là bộ phù hợp.",
  products: [],
  builds: [],
  offers: [],
  created_at: "2026-12-26T00:00:00Z",
  completed_at: "2026-12-26T00:00:05Z",
  ...extra,
});
const build: BuildCard = {
  build_id: "b1",
  version_id: "v1",
  version: 1,
  kind: "recommended",
  budget: 25_000_000,
  total_price: 24_900_000,
  current_total_price: 24_900_000,
  over_budget_by: null,
  available: true,
  verdict: "needs_check",
  score: 0.8,
  parts: [{part_type: "cpu", product_id: null, variant_id: null, name: "Ryzen 5 7600", quantity: 1, unit_price: 0, owned: true, available: true}],
  checks: ["UNKNOWN: Chưa rõ chiều cao tản nhiệt."],
};
const cartOffer: Offer = {
  id: "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
  action: "add_to_cart",
  items: [{product_id: "p1", variant_id: VARIANT, name: "RTX 5060", quantity: 2, unit_price: 9_000_000}],
  total_price: 18_000_000,
  owned: [],
  checks: [],
};

const json = (data: unknown, status = 200, message = "SUCCESS") => Response.json({data, message, errors: []}, {status});
const frame = (event: string, data: unknown = null, message = "SUCCESS") => `event: ${event}\ndata: ${JSON.stringify({data, message, errors: []})}\n\n`;
const sse = (...frames: string[]) => new Response(frames.join(""), {headers: {"content-type": "text/event-stream"}});
const started = frame("start", {turn_id: "t1", turn_no: 1});

type Handler = (body: Record<string, unknown>) => Response | Promise<Response>;
let routes: Record<string, Handler>;
let calls: {key: string; body: Record<string, unknown>}[];
let client: QueryClient;

beforeEach(() => {
  window.sessionStorage.clear();
  window.history.replaceState(null, "", "/vi/assistant");
  window.matchMedia = vi.fn().mockReturnValue({matches: true});
  calls = [];
  client = new QueryClient({defaultOptions: {queries: {retry: false}}});
  routes = {
    "GET /api/backend/identity-service/users/me": () => json({accountId: "u1", email: "a@b.c", firstName: "A", lastName: "B", role: "CUSTOMER"}),
    "GET /api/ai/conversations": () => json({items: [], has_more: false}),
    "POST /api/ai/conversations": () => json({id: CONVERSATION, title: null, created_at: "", updated_at: ""}, 201),
  };
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: string, init: RequestInit = {}) => {
      const key = `${init.method ?? "GET"} ${input.split("?")[0]}`;
      const body = init.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
      calls.push({key, body});
      return routes[key]?.(body) ?? json(null, 404, "NOT_FOUND");
    }),
  );
  client.setQueryData(authKeys.profile, {accountId: "u1"});
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const CHAT = `POST /api/ai/conversations/${CONVERSATION}/chat`;
const TURNS = `GET /api/ai/conversations/${CONVERSATION}/turns`;
const callsTo = (key: string) => calls.filter((call) => call.key === key);

function mount(props: Parameters<typeof AssistantPage>[0] = {}) {
  return render(
    <QueryClientProvider client={client}>
      <NextIntlClientProvider locale="vi" messages={messages} timeZone="Asia/Ho_Chi_Minh">
        <AssistantProvider>
          <AssistantPage {...props} />
          <SignInDialog />
        </AssistantProvider>
      </NextIntlClientProvider>
    </QueryClientProvider>,
  );
}

const box = () => screen.getByRole("textbox", {name: "Tin nhắn cho trợ lý"});
async function ask(text: string) {
  await userEvent.type(box(), `${text}{Enter}`);
}

it("answers in a new conversation and shows the build with what is not confirmed", async () => {
  routes[CHAT] = () => sse(started, frame("delta", {text: "bỏ đi"}), frame("searching"), frame("delta", {text: "Đây"}), frame("completed", turn({builds: [build]})));
  mount();
  await ask("Ráp PC");

  expect(await screen.findByText("Đây là bộ phù hợp.")).toBeInTheDocument();
  expect(screen.queryByText(/bỏ đi/)).not.toBeInTheDocument();
  expect(screen.getByText("Có điểm chưa xác nhận được")).toBeInTheDocument();
  expect(screen.getByText("Chưa rõ chiều cao tản nhiệt.")).toBeInTheDocument();
  expect(screen.getByText("Bạn đã có")).toBeInTheDocument();
  expect(box()).toHaveValue("");
  expect(window.location.search).toBe(`?conversationId=${CONVERSATION}`);

  await userEvent.click(screen.getByRole("button", {name: "Có bộ nào rẻ hơn không?"}));
  await waitFor(() => expect(callsTo(CHAT)).toHaveLength(2));
  expect(callsTo(CHAT)[1].body.message).toBe("Có bộ nào rẻ hơn không?");
  expect(callsTo("POST /api/ai/conversations")).toHaveLength(1);
});

it("fetches the saved answer when the connection drops", async () => {
  routes[CHAT] = () => sse(started, frame("delta", {text: "Đang"}));
  routes[TURNS] = () => json({items: [turn({assistant_text: "Câu trả lời đã lưu."})], has_more: false});
  mount();
  await ask("Ráp PC");

  expect(await screen.findByText("Mất kết nối, đang lấy lại câu trả lời…")).toBeInTheDocument();
  expect(await screen.findByText("Câu trả lời đã lưu.", undefined, {timeout: 4000})).toBeInTheDocument();
  expect(callsTo(CHAT)).toHaveLength(1);
});

it("sends a failed message again as the same request", async () => {
  let failed = false;
  routes[CHAT] = () => {
    if (failed) return sse(started, frame("completed", turn()));
    failed = true;
    return sse(started, frame("error", null, "AI_RUN_FAILED"));
  };
  mount();
  await ask("Ráp PC");
  expect(await screen.findByText("Trợ lý chưa trả lời được")).toBeInTheDocument();

  await userEvent.click(screen.getByRole("button", {name: "Gửi lại"}));
  expect(await screen.findByText("Đây là bộ phù hợp.")).toBeInTheDocument();
  const [first, second] = callsTo(CHAT);
  expect(second.body).toEqual(first.body);
});

it("says that the server is busy and lets the customer try again", async () => {
  routes[CHAT] = () => sse(started, frame("error", null, "AI_SERVER_BUSY"));
  mount();
  await ask("Ráp PC");
  expect(await screen.findByText("Server đang bận, vui lòng thử lại sau ít phút.")).toBeInTheDocument();
  expect(screen.getByRole("button", {name: "Gửi lại"})).toBeInTheDocument();
});

it.each([
  ["42", "Bạn gửi lại được sau 42 giây."],
  ["61", "Bạn gửi lại được sau 2 phút."],
  ["7201", "Bạn gửi lại được sau 3 giờ."],
])("says how long to wait after too many messages (%s s)", async (seconds, text) => {
  routes[CHAT] = () =>
    Response.json({data: null, message: "AI_RATE_LIMITED", errors: [{field: "retry_after_seconds", message: seconds}]}, {status: 429});
  mount();
  await ask("Ráp PC");
  expect(await screen.findByText(text)).toBeInTheDocument();
  expect(screen.queryByText("Trợ lý chưa trả lời được")).not.toBeInTheDocument();

  routes[CHAT] = () => sse(started, frame("completed", turn()));
  await userEvent.click(screen.getByRole("button", {name: "Gửi lại"}));
  expect(await screen.findByText("Đây là bộ phù hợp.")).toBeInTheDocument();
});

it("asks a visitor to sign in and keeps the question", async () => {
  client.removeQueries({queryKey: authKeys.profile});
  routes = {};
  vi.stubGlobal("fetch", vi.fn(async () => json(null, 401, "UNAUTHORIZED")));
  mount();
  await userEvent.click(screen.getByRole("button", {name: "Lịch sử trò chuyện"}));
  expect(await screen.findByText("Đăng nhập để xem lại các cuộc trò chuyện.")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", {name: "Đóng"}));
  await ask("Ráp PC");
  expect(screen.getByText("login form")).toBeInTheDocument();
  expect(box()).toHaveValue("Ráp PC");
});

it("fills the cart only on the click, with the card's own key and total", async () => {
  routes[CHAT] = () => sse(started, frame("completed", turn({builds: [build], offers: [cartOffer]})));
  routes["POST /api/backend/order-service/cart/additions"] = () =>
    json({id: "c", items: [{productVariantId: VARIANT, quantity: 2, subtotal: 18_000_000, available: true}], totalItems: 2, subtotalAmount: 18_000_000});
  mount();
  await ask("Thêm vào giỏ");
  const card = within(await screen.findByRole("region", {name: "Thêm 1 sản phẩm vào giỏ"}));
  expect(callsTo("POST /api/backend/order-service/cart/additions")).toHaveLength(0);
  expect(screen.queryByRole("button", {name: "Thêm cả bộ vào giỏ"})).not.toBeInTheDocument();

  await userEvent.click(card.getByRole("button", {name: "Thêm vào giỏ"}));
  expect(await card.findByText("Đã thêm vào giỏ")).toBeInTheDocument();
  expect(callsTo("POST /api/backend/order-service/cart/additions").map((call) => call.body)).toEqual([
    {idempotencyKey: cartOffer.id, expectedTotal: 18_000_000, items: [{productVariantId: VARIANT, quantity: 2}]},
  ]);
});

it("puts several builds in tabs and remembers on return that one was saved", async () => {
  const second: BuildCard = {...build, build_id: "b2", version_id: "v2", version: 2, kind: "cheaper", total_price: 12_000_000, parts: [{...build.parts[0], name: "CPU of the second"}]};
  routes[CHAT] = () => sse(started, frame("completed", turn({builds: [build, second]})));
  routes["PUT /api/backend/catalog-service/pc-builds/b1/saved"] = () => json({});
  mount();
  await ask("build máy");

  const tabs = await screen.findAllByRole("tab");
  expect(tabs).toHaveLength(2);
  expect(tabs[1]).toHaveTextContent(/Bộ 2.*Rẻ hơn.*12.000.000/);
  expect(screen.queryByText("CPU of the second")).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", {name: "Lưu bộ máy"}));
  await screen.findByText("Đã lưu bộ máy");

  await userEvent.click(tabs[1]);
  expect(screen.getByText("CPU of the second")).toBeVisible();
  expect(screen.getByRole("button", {name: "Lưu bộ máy"})).toBeVisible();
  await userEvent.click(tabs[0]);
  expect(screen.getByText("Đã lưu bộ máy")).toBeVisible();
  await waitFor(() => expect(screen.queryByRole("button", {name: "Lưu bộ máy"})).not.toBeInTheDocument());
});

it("saves a build and adds its parts to the cart from the card itself, without those the customer owns", async () => {
  const parts = [...build.parts, {part_type: "gpu", product_id: null, variant_id: VARIANT, name: "RTX 5060", quantity: 1, unit_price: 9_000_000, current_unit_price: 8_500_000, owned: false, available: true}];
  routes[CHAT] = () => sse(started, frame("completed", turn({builds: [{...build, parts}]})));
  routes["PUT /api/backend/catalog-service/pc-builds/b1/saved"] = () => json({});
  routes["POST /api/backend/order-service/cart/additions"] = () => json({id: "c", items: [], totalItems: 1, subtotalAmount: 8_500_000});
  mount();
  await ask("Ráp PC");
  await userEvent.click(await screen.findByRole("button", {name: "Lưu bộ máy"}));
  expect(await screen.findByText("Đã lưu bộ máy")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", {name: "Thêm cả bộ vào giỏ"}));
  expect(await screen.findByRole("link", {name: "Đã thêm, xem giỏ hàng"})).toHaveAttribute("href", `/cart?items=${VARIANT}`);
  const [added] = callsTo("POST /api/backend/order-service/cart/additions");
  expect(added.body).toMatchObject({expectedTotal: 8_500_000, items: [{productVariantId: VARIANT, quantity: 1}]});
});

it("puts a question about a product in the box for the customer to finish", async () => {
  const product = {id: "p1", slug: "rtx-5060", name: "RTX 5060", image_url: null, price_from: 9_000_000, price_to: 9_000_000, in_stock: true};
  routes[CHAT] = () => sse(started, frame("completed", turn({assistant_text: "Có một card.", products: [product]})));
  mount();
  await ask("Card nào?");
  await userEvent.click(await screen.findByRole("button", {name: "Hỏi thêm về RTX 5060"}));
  expect(box()).toHaveValue("Tư vấn giúp mình về RTX 5060: hợp với ai, có gì cần lưu ý?");
  expect(callsTo(CHAT)).toHaveLength(1);
});

it("explains a changed price and a card that was used before", async () => {
  routes[CHAT] = () => sse(started, frame("completed", turn({offers: [cartOffer]})));
  let changed = true;
  routes["POST /api/backend/order-service/cart/additions"] = () =>
    changed ? json(null, 409, "CART_PRICE_CHANGED") : json({id: "c", items: [], totalItems: 0, subtotalAmount: 0});
  mount();
  await ask("Thêm vào giỏ");
  await userEvent.click(await screen.findByRole("button", {name: "Thêm vào giỏ"}));
  expect(await screen.findByText(/Giá vừa thay đổi/)).toBeInTheDocument();
  changed = false;
  await userEvent.click(screen.getByRole("button", {name: "Thêm vào giỏ"}));
  expect(await screen.findByText(/Thẻ này đã được dùng trước đó/)).toBeInTheDocument();
});

it("saves a build under the name the customer gave", async () => {
  const offer: Offer = {id: "o", action: "save_build", build_id: "b1", version_id: "v1", version: 1, name: "Máy của An", total_price: 1, items: [], owned: [], checks: []};
  routes[CHAT] = () => sse(started, frame("completed", turn({offers: [offer]})));
  routes["PUT /api/backend/catalog-service/pc-builds/b1/saved"] = () => json({});
  mount();
  await ask("Lưu bộ 1");
  await userEvent.click(await screen.findByRole("button", {name: "Lưu bộ máy"}));
  expect(await screen.findByText(/^Đã lưu/)).toBeInTheDocument();
  expect(callsTo("PUT /api/backend/catalog-service/pc-builds/b1/saved")[0].body).toEqual({versionId: "v1", name: "Máy của An"});
});

it("opens a conversation from the history, deletes it, and starts over", async () => {
  routes["GET /api/ai/conversations"] = () => json({items: [{id: SAVED_CONVERSATION, title: "Hỏi card", created_at: "2026-12-26T00:00:00Z", updated_at: "2026-12-26T00:00:00Z"}], has_more: false});
  routes[`GET /api/ai/conversations/${SAVED_CONVERSATION}/turns`] = () => json({items: [turn({user_text: "Card nào?", assistant_text: "RTX 5060."})], has_more: false});
  routes[`DELETE /api/ai/conversations/${SAVED_CONVERSATION}`] = () => json(null);
  mount();
  await userEvent.click(screen.getByRole("button", {name: "Lịch sử trò chuyện"}));
  await userEvent.click(await screen.findByRole("button", {name: /^Hỏi card/}));
  expect(await screen.findByText("RTX 5060.")).toBeInTheDocument();
  await waitFor(() => expect(screen.queryByRole("button", {name: /^Hỏi card/})).not.toBeInTheDocument());

  await userEvent.click(screen.getByRole("button", {name: "Lịch sử trò chuyện"}));
  await userEvent.click(screen.getByRole("button", {name: "Xóa cuộc trò chuyện Hỏi card"}));
  await userEvent.click(within(screen.getByRole("alertdialog")).getByRole("button", {name: "Xóa"}));
  expect(await screen.findByText("Bạn đang tìm gear gì?")).toBeInTheDocument();
  expect(window.location.search).toBe("");
});

it("waits for an answer that was still being written when the page was reloaded", async () => {
  let done = false;
  routes[TURNS] = () => {
    const response = json({items: [done ? turn() : turn({status: "running", assistant_text: null})], has_more: false});
    done = true;
    return response;
  };
  mount({conversationId: CONVERSATION});
  expect(await screen.findByText("Mất kết nối, đang lấy lại câu trả lời…")).toBeInTheDocument();
  expect(await screen.findByText("Đây là bộ phù hợp.", undefined, {timeout: 4000})).toBeInTheDocument();
});

it("forgets the conversation when another account signs in", async () => {
  routes[CHAT] = () => sse(started, frame("completed", turn()));
  mount();
  await ask("Ráp PC");
  await screen.findByText("Đây là bộ phù hợp.");
  client.setQueryData(authKeys.profile, {accountId: "u2"});
  await waitFor(() => expect(screen.queryByText("Đây là bộ phù hợp.")).not.toBeInTheDocument());
});
