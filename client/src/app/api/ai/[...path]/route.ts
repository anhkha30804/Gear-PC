import {STATIC_MESSAGE_KEYS} from "@/lib/api/contracts/common";
import {envelope} from "@/lib/api/envelope";
import {handleBffRequest} from "@/lib/bff/proxy";
import {AI_FEATURES_ENABLED} from "@/lib/config/features";

type RouteContext = {params: Promise<{path: string[]}>};

async function handle(request: Request, context: RouteContext) {
  if (!AI_FEATURES_ENABLED) {
    return Response.json(envelope(null, STATIC_MESSAGE_KEYS.AI_BACKEND_UNAVAILABLE, [{code: "AI_DISABLED"}]), {status: 503});
  }
  const {path} = await context.params;
  return handleBffRequest(request, "ai", path);
}

export const GET = handle;
export const POST = handle;
export const PUT = handle;
export const PATCH = handle;
export const DELETE = handle;
export const OPTIONS = handle;
