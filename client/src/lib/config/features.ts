/**
 * Turns on everything that needs an AI service: the assistant, product comparison, and the PC builder's compatibility
 * checks, presets and auto-optimize. Off unless NEXT_PUBLIC_AI_ENABLED is "true"; Next.js inlines it at build time.
 */
export const AI_FEATURES_ENABLED = process.env.NEXT_PUBLIC_AI_ENABLED === "true";
