import assert from "node:assert/strict";
import test from "node:test";

import demoMetrics from "../data/demo_metrics.json" with { type: "json" };
import {
  accountFocus,
  cohortCellDetail,
  dashboardInsights,
  movementTotals,
  rangeMonths,
} from "./dashboard.ts";
import type { DemoMetrics } from "./metrics.ts";

const metrics = demoMetrics as DemoMetrics;

test("rangeMonths returns the requested trailing window", () => {
  const months = rangeMonths(metrics.movement.months, 6);

  assert.equal(months.length, 6);
  assert.equal(months.at(-1)?.month, metrics.overview.as_of_month);
});

test("movementTotals summarizes a selected window", () => {
  const totals = movementTotals(rangeMonths(metrics.movement.months, 3));

  assert.ok(totals.new > 0);
  assert.ok(totals.expansion > 0);
  assert.ok(totals.contraction < 0);
  assert.ok(totals.churn < 0);
  assert.equal(
    totals.net,
    totals.new + totals.expansion + totals.contraction + totals.churn + totals.reactivation,
  );
});

test("dashboardInsights explains the latest revenue story", () => {
  const insights = dashboardInsights(metrics);

  assert.equal(insights.length, 4);
  assert.match(insights[0].detail, /expansion/i);
  assert.match(insights[1].detail, /churn/i);
  assert.match(insights[2].detail, /watchlist/i);
});

test("cohortCellDetail finds retained customers for a cohort age", () => {
  const cohort = metrics.cohorts.cohorts[0];
  const detail = cohortCellDetail(cohort, 3);

  assert.equal(detail.cohort, cohort.cohort);
  assert.equal(detail.ageMonth, 3);
  assert.ok(detail.retainedCustomers > 0);
  assert.ok(detail.retentionPct < 1);
});

test("accountFocus gives a readable account summary", () => {
  const account = metrics.at_risk.accounts[0];
  const focus = accountFocus(account);

  assert.equal(focus.company, account.company);
  assert.match(focus.headline, /risk/i);
  assert.ok(focus.reasonText.length > 0);
});
