import Link from "next/link";

export default function NotFound() {
  return (
    <div className="page-head">
      <h1>No page here</h1>
      <p>
        <Link href="/">Go to the overview</Link>
      </p>
    </div>
  );
}
