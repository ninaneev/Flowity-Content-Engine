/**
 * Content pillars and the posting rotation.
 * Keys are stored in posts.pillar (backend VALID_PILLARS): never rename them.
 */
import { addDays, format, getDay, startOfDay } from "date-fns";
import { parseApiDate } from "./postDates.js";

export const PILLARS = {
  workflow: {
    key: "workflow",
    label: "Workflow",
    description: "Exact process, numbered steps, usually with a diagram.",
    goal: "Save + follow",
    color: "#22D3EE",
  },
  proof: {
    key: "proof",
    label: "Proof",
    description: "Real reading, result or numbers that show the method works.",
    goal: "Want Flowity",
    color: "#A3E635",
  },
  build: {
    key: "build",
    label: "Build in public",
    description: "What was built, bugs, numbers.",
    goal: "Follow",
    color: "#FB923C",
  },
  pov: {
    key: "pov",
    label: "Point of view",
    description: "Strong take on growth, signals, outreach.",
    goal: "Comments",
    color: "#F472B6",
  },
  story: {
    key: "story",
    label: "Story",
    description: "Founder story and lesson.",
    goal: "Trust",
    color: "#FCD34D",
  },
  pesquisa: {
    key: "pesquisa",
    label: "Research",
    description: "The research: what was found and what it means.",
    goal: "Authority",
    color: "#A78BFA",
  },
  site: {
    key: "site",
    label: "Site piece",
    description: "A published journal or blog piece, with its link.",
    goal: "Visit the site",
    color: "#34D399",
  },
};

/** Flowity company page pillars (posted Mon/Wed/Fri, outside the personal rotation). */
export const COMPANY_PILLARS = {
  company_method: {
    key: "company_method",
    label: "Proof of method",
    description: "How Flowity reads a company: the steps, shown plainly.",
    goal: "Trust the method",
    color: "#1CD8DE",
  },
  company_problem: {
    key: "company_problem",
    label: "Client problem",
    description: "A signal companies miss and what it costs them.",
    goal: "Recognise the pain",
    color: "#60A5FA",
  },
  company_trust: {
    key: "company_trust",
    label: "Trust in AI decisions",
    description: "When AI can be trusted with a business decision, and how to check it.",
    goal: "Authority",
    color: "#C084FC",
  },
  company_behind: {
    key: "company_behind",
    label: "Behind Flowity",
    description: "The craft and the standards behind the work.",
    goal: "Professionalism",
    color: "#F9A8D4",
  },
};
Object.assign(PILLARS, COMPANY_PILLARS);

export const COMPANY_PILLAR_KEYS = Object.keys(COMPANY_PILLARS);

/** Rotation order; the plan walks it and wraps around. */
export const PILLAR_ROTATION = ["workflow", "proof", "build", "pov", "story"];
/** Everything the editor offers for Nina's own LinkedIn (old rotation keys stay valid for old posts). */
export const PERSONAL_PILLARS = [...PILLAR_ROTATION, "pesquisa", "site"];
export const ALL_PILLARS = [...PERSONAL_PILLARS, ...COMPANY_PILLAR_KEYS];

/**
 * ONE PLACE TO CHANGE THE SCHEDULE (decision of 7 Dec 2026: Mon/Wed/Fri only).
 * Weekday (date-fns getDay, 0 = Sunday) -> pillar. To go back to 7 days on the old rotation,
 * set WEEKDAY_PILLARS = null and POSTING_DAYS = [0, 1, 2, 3, 4, 5, 6].
 */
export const WEEKDAY_PILLARS = { 1: "pov", 3: "pesquisa", 5: "site" };

/** Pillars offered in the editor for a channel (see CHANNELS[...].pillars). */
export function pillarsForChannel(set) {
  if (set === "company") return COMPANY_PILLAR_KEYS;
  if (set === "personal") return PERSONAL_PILLARS;
  return ALL_PILLARS;
}

/** Posting days as date-fns getDay() numbers (0 = Sunday). */
export const POSTING_DAYS = WEEKDAY_PILLARS ? Object.keys(WEEKDAY_PILLARS).map(Number) : [0, 1, 2, 3, 4, 5, 6];

export const dayKey = (date) => format(date, "yyyy-MM-dd");

function postTime(post) {
  return parseApiDate(post.scheduled_at || post.published_at);
}

/**
 * Plans the expected pillar for every posting day up to `until`.
 *
 * - Starts after the pillar of the most recent published post (from the day after it),
 *   or at the first rotation pillar on the first posting day >= today when nothing is published.
 * - A day with posts: each post's expected pillar is rotation[cursor]; a post whose pillar differs is
 *   "off-structure"; the cursor then moves to the pillar after the one actually posted.
 *   A post without a pillar just takes one slot.
 * - A past posting day with no post (skipped) does not advance the cursor.
 * - A future posting day with no post gets a suggested pillar and advances the cursor.
 * - Non-posting days are only walked when they have posts (so a weekend post still counts).
 *
 * Returns { days: { "yyyy-MM-dd": { pillar, suggested } }, posts: { [id]: { expected, offStructure } } }.
 */
export function planPillars({
  posts = [],
  today = new Date(),
  until,
  rotation = PILLAR_ROTATION,
  postingDays = POSTING_DAYS,
  weekdayPillars = WEEKDAY_PILLARS,
}) {
  const days = {};
  const postPlan = {};
  const hoje = startOfDay(today);
  const fim = startOfDay(until || today);

  // Fixed weekday map: the pillar depends only on the day, so there is no cursor and no anchor.
  const anchor = weekdayPillars ? undefined : posts
    .filter((p) => p.status === "published" && rotation.includes(p.pillar) && postTime(p))
    .sort((a, b) => postTime(b) - postTime(a))[0];

  let cursor = 0;
  let start = hoje;
  if (anchor) {
    cursor = (rotation.indexOf(anchor.pillar) + 1) % rotation.length;
    start = addDays(startOfDay(postTime(anchor)), 1);
  }

  const byDay = {};
  posts
    .filter((p) => p.scheduled_at && (!anchor || p.id !== anchor.id))
    .sort((a, b) => parseApiDate(a.scheduled_at) - parseApiDate(b.scheduled_at))
    .forEach((p) => {
      const key = dayKey(parseApiDate(p.scheduled_at));
      (byDay[key] ||= []).push(p);
    });

  for (let d = start, guard = 0; d <= fim && guard < 1000; d = addDays(d, 1), guard += 1) {
    const key = dayKey(d);
    const doDia = byDay[key] || [];
    const isPostingDay = postingDays.includes(getDay(d));

    if (doDia.length > 0) {
      days[key] = { pillar: weekdayPillars ? weekdayPillars[getDay(d)] : rotation[cursor], suggested: false };
      for (const post of doDia) {
        const expected = weekdayPillars ? weekdayPillars[getDay(d)] : rotation[cursor];
        postPlan[post.id] = {
          expected,
          offStructure: Boolean(post.pillar) && Boolean(expected) && post.pillar !== expected,
        };
        const idx = rotation.indexOf(post.pillar);
        cursor = idx >= 0 ? (idx + 1) % rotation.length : (cursor + 1) % rotation.length;
      }
    } else if (isPostingDay && d >= hoje) {
      days[key] = { pillar: weekdayPillars ? weekdayPillars[getDay(d)] : rotation[cursor], suggested: true };
      cursor = (cursor + 1) % rotation.length;
    }
    // past posting day with no post: skipped, cursor stays
  }

  return { days, posts: postPlan };
}
