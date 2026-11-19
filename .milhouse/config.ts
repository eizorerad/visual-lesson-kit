// Milhouse config. Every key is optional; the values below are the defaults.
export default {
  // The agent that runs every step: "claude" (Claude Code) or "codex" (Codex CLI).
  // Any step can use the other one, e.g. phases: { verify: { harness: "codex" } } for an independent reviewer.
  harness: "claude",

  // Model of that harness. "" = its default (claude: sonnet, codex: what your Codex config says).
  // Override per step with phases.<step>.model.
  model: "",

  // Extra command-line arguments per harness, e.g. { codex: ["-p", "milhouse"] } to use a Codex profile.
  harnessArgs: { claude: [], codex: [] },

  // Phases to run, in this order. Remove "merge" to review the verified branch yourself.
  pipeline: ["scan", "validate", "plan", "consolidate", "exec", "merge"],

  // Stop after the first phase with a failed item (default: continue with what worked).
  failFast: false,

  // Retries per item, and per step also: harness, model (a full id such as "claude-opus-5-5" pins a version,
  // an alias such as "opus" follows the newest) and rules (extra instructions for that step only).
  // An exec retry is a repair round that feeds the failure back to the agent.
  // verify is the reviewer that checks every issue inside exec.
  phases: {
    scan: { retries: 2 },
    validate: { workers: 5, retries: 2 },
    plan: { workers: 5, retries: 2 },
    consolidate: { retries: 2 },
    exec: { retries: 2 },
    verify: { retries: 1 },
  },

  // Spending limit for one run, in USD. 0 = unlimited. Codex reports tokens, not dollars: it cannot be capped.
  budget: 50,

  project: { name: "", language: "", framework: "", description: "" },

  // At least one build/lint/test must pass for automatic merge. Setup alone does not count.
  commands: { setup: "", build: "", lint: "", test: "" },

  // Rules injected into every prompt, and globs agents must not change (enforced after exec).
  rules: [],
  neverTouch: [], // e.g. ["migrations/**", ".env*"]

  // evidence: validate cites real code. placeholder: no new TODO/FIXME/stubs. diffHygiene: no trailing whitespace or conflict markers.
  // dod: commands pass and the reviewer confirms the acceptance criteria.
  gates: { evidence: true, diffHygiene: true, placeholder: true, dod: true },
};
