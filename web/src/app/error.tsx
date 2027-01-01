"use client";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <div className="page-head">
      <h1>The numbers didn’t load</h1>
      <p>
        Check that the API is running with <code>uv run recurve serve</code> and that this account
        has been imported.
      </p>
      <button className="more" onClick={reset} type="button">
        Try again
      </button>
    </div>
  );
}
