// Runs .github/locked-files.mjs against a stand-in for GitHub's API: node --test tests/locked-files.test.mjs
// The script is the same file in every FamilyFi repository.

import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { fingerprint, isLocked } from "../.github/locked-files.mjs";

const SCRIPT = fileURLToPath(
  new URL("../.github/locked-files.mjs", import.meta.url),
);
const LABEL = "rules_approved";
const file = (filename, sha = "a") => ({ filename, sha, status: "modified" });
const record = (files, at, login = "github-actions[bot]") => ({
  user: { login },
  created_at: at,
  body: `<!-- locked-files: ${fingerprint(files)} -->`,
});

// Answers the script's reads from STATE and prints each write.
const API = `
const state = JSON.parse(process.env.STATE);
globalThis.fetch = async (url, { method = "GET", body } = {}) => {
  const path = new URL(url).pathname.split("/").slice(4).join("/");
  if (method !== "GET") console.log("WRITE " + method + " " + path);
  const reads = { "pulls/1": state.pull, "pulls/1/files": state.files, "pulls/1/commits": state.commits,
    "issues/1/events": state.events, "issues/1/comments": state.comments };
  return { ok: true, status: 200, json: async () => (method === "GET" ? reads[path] : {}) };
};`;

function check({
  files = [file("AGENTS.md")],
  label = null,
  comments = [],
  commits = [],
  author = "nickberardi",
  event = {},
}) {
  const state = {
    files,
    comments,
    commits,
    pull: {
      user: { login: author },
      created_at: "2026-01-01T00:00:00Z",
      changed_files: files.length,
      labels: label ? [{ name: LABEL }] : [],
      head: { sha: "head" },
    },
    events: label
      ? [{ event: "labeled", label: { name: LABEL }, created_at: label }]
      : [],
  };
  const env = {
    ...process.env,
    STATE: JSON.stringify(state),
    GITHUB_REPOSITORY: "owner/repo",
    PR_NUMBER: "1",
    GH_TOKEN: "none",
    WAIT_MS: "1",
    EVENT_ACTION: event.action ?? "synchronize",
    EVENT_LABEL: event.label ?? "",
    EVENT_HEAD: event.head ?? "head",
  };
  const run = spawnSync(
    process.execPath,
    ["--import", `data:text/javascript,${encodeURIComponent(API)}`, SCRIPT],
    {
      env,
      encoding: "utf8",
    },
  );
  assert.equal(run.stderr, "");
  return {
    passed: run.status === 0,
    writes: run.stdout.match(/^WRITE .*$/gm) ?? [],
  };
}

const EARLY = "2026-01-02T00:00:00Z";
const LATE = "2026-01-02T00:01:00Z";
const labelled = { action: "labeled", label: LABEL };
const REMOVED = [`WRITE DELETE issues/1/labels/${LABEL}`];

test("passes a change to open files", () => {
  assert.deepEqual(check({ files: [file("README.md")] }), {
    passed: true,
    writes: [],
  });
});

test("fails a locked change until the label is added, and records what it covers", () => {
  assert.deepEqual(check({}), { passed: false, writes: [] });
  assert.deepEqual(check({ label: EARLY, event: labelled }), {
    passed: true,
    writes: ["WRITE POST issues/1/comments"],
  });
  assert.deepEqual(
    check({ label: EARLY, comments: [record([file("AGENTS.md")], LATE)] }),
    { passed: true, writes: [] },
  );
});

test("takes the label off when a locked file changes after it", () => {
  const comments = [record([file("AGENTS.md", "before")], LATE)];
  assert.deepEqual(check({ label: EARLY, comments }), {
    passed: false,
    writes: REMOVED,
  });
});

test("leaves a label alone that its own run has not recorded", () => {
  assert.deepEqual(check({ label: EARLY }), { passed: false, writes: [] });
  assert.deepEqual(
    check({ label: EARLY, event: { ...labelled, head: "older" } }),
    { passed: false, writes: [] },
  );
});

test("ignores a record someone else wrote", () => {
  const comments = [record([file("AGENTS.md")], LATE, "nickberardi")];
  assert.deepEqual(check({ label: EARLY, comments }), {
    passed: false,
    writes: [],
  });
});

test("passes only Dependabot's own verified commits, and only in workflows", () => {
  const files = [file(".github/workflows/ci.yml")];
  const commit = (login, verified) => ({
    author: { login },
    commit: { verification: { verified } },
  });
  const author = "dependabot[bot]";
  assert.equal(
    check({ files, author, commits: [commit(author, true)] }).passed,
    true,
  );
  assert.equal(
    check({ files, author, commits: [commit(author, false)] }).passed,
    false,
  );
  assert.equal(
    check({
      files,
      author,
      commits: [commit(author, true), commit("nickberardi", true)],
    }).passed,
    false,
  );
  assert.equal(
    check({
      files: [file("AGENTS.md")],
      author,
      commits: [commit(author, true)],
    }).passed,
    false,
  );
});

test("locks this test and the workflows", () => {
  for (const name of [
    "tests/locked-files.test.mjs",
    ".github/workflows/locked-files.yml",
  ])
    assert.equal(isLocked(name), true);
});
