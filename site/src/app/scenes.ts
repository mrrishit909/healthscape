/** Scene registry (VISUAL_DESIGN 3.1). `address` (S00 overlay + S01) is static HTML in index.html so the LCP headline paints before JS. */
export interface SceneDef { id: string; code: string; nav: string | null; track: string; landing: number; title: string }
// A landing is a rest point: never inside the scene heading's scrubbed reveal window (S08 lands on its window end, 0.65).
export const SCENES: SceneDef[] = [
  { id: "address", code: "S01", nav: "ADDRESS", track: "200vh", landing: 0.78, title: "One question, asked of every county." },
  { id: "estimates", code: "S02", nav: "ESTIMATES", track: "300vh", landing: 0.1, title: "What the numbers are, and what they are not." },
  { id: "people", code: "S03a", nav: "PEOPLE", track: "300vh", landing: 0.1, title: "Where the people are." },
  { id: "places", code: "S03b", nav: "PLACES", track: "300vh", landing: 0.1, title: "Every county counts once." },
  { id: "small", code: "S04", nav: "SMALL PLACES", track: "300vh", landing: 0.1, title: "Small places, pulled in." },
  { id: "together", code: "S05", nav: "TOGETHER", track: "250vh", landing: 0.1, title: "Measures that move together." },
  { id: "beds", code: "S06", nav: "BEDS", track: "300vh", landing: 0.1, title: "Beds have an address too, then the queue." },
  { id: "evidence", code: "S07", nav: "EVIDENCE", track: "250vh", landing: 0.05, title: "How we know." },
  { id: "slide", code: "SLIDE", nav: "THE SLIDE", track: "auto", landing: 0, title: "Slide through the country." },
  { id: "closing", code: "S08", nav: null, track: "200vh", landing: 0.65, title: "Health has an address, again." },
];
export const NAV_ITEMS = SCENES.filter((s) => s.nav).map((s) => ({ id: s.id, label: s.nav! }));
export const navActive = (scene: string | null) => (scene === "closing" ? "slide" : scene ?? "address");
export const sceneIndex = (id: string) => SCENES.findIndex((s) => s.id === id);
export const LINKS = {
  site: "https://mrrishit909.github.io/healthscape/",
  source: "https://github.com/mrrishit909/healthscape",
} as const;
