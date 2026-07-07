"use client";

export default function Error() {
  return (
    <main className="flex min-h-dvh items-center bg-paper px-5 py-8 text-ink sm:px-8">
      <div className="mx-auto max-w-xl">
        <p className="font-mono text-xs uppercase text-amber-ink">Error</p>
        <h1 className="mt-4 font-serif text-4xl leading-tight">Dashboard data did not load.</h1>
        <p className="mt-4 leading-7 text-grey-600">
          Refresh the page or check the API URL. The hosted build also includes bundled demo
          data as a fallback.
        </p>
      </div>
    </main>
  );
}
