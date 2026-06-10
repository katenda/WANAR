/** Shared track colors for Fundamentals, Mental Health, and Dementia. */

export function bookThemeClass(sourceType: string): string {
  if (sourceType === "fundamentals") return "theme-fundamentals";
  if (sourceType === "mental_health") return "theme-mental";
  if (sourceType === "dementia") return "theme-dementia";
  return "theme-other";
}

export const BOOK_LABELS: Record<string, string> = {
  fundamentals: "Fundamentals",
  mental_health: "Mental Health",
  dementia: "Dementia",
};
