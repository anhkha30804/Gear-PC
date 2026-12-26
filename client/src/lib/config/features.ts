/**
 * Turns on everything that needs the AI assistant: its page, the "Ask AI" buttons and product comparison. Off unless NEXT_PUBLIC_AI_ENABLED is "true"; Next.js inlines it at build time.
 */
export const AI_FEATURES_ENABLED = process.env.NEXT_PUBLIC_AI_ENABLED === "true";

/** The PC builder's automatic build, ready-made builds and per-part verdicts. No service answers those calls now. */
export const BUILDER_SUGGESTIONS_ENABLED: boolean = false;
