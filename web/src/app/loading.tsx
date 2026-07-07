export default function Loading() {
  return (
    <main className="min-h-dvh bg-paper px-5 py-8 text-ink sm:px-8">
      <div className="mx-auto max-w-7xl">
        <div className="h-10 w-36 rounded bg-grey-100" />
        <div className="mt-12 h-16 max-w-2xl rounded bg-grey-100" />
        <div className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }, (_, index) => (
            <div className="h-28 rounded border border-grey-200 bg-grey-50" key={index} />
          ))}
        </div>
        <div className="mt-10 h-80 rounded border border-grey-200 bg-grey-50" />
      </div>
    </main>
  );
}
