"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const pages = [
  { href: "/", label: "Overview" },
  { href: "/movement/", label: "Movement" },
  { href: "/cohorts/", label: "Cohorts" },
  { href: "/customers/", label: "Customers" },
  { href: "/definitions/", label: "Definitions" },
];

export function Nav() {
  const pathname = usePathname();
  return (
    <header className="masthead">
      <Link className="brand" href="/">
        <svg aria-hidden="true" height="20" viewBox="0 0 20 20" width="20">
          <path d="M1 19V9h4v10zM8 13V6h4v7zM15 8V1h4v7z" fill="currentColor" />
        </svg>
        Recurve
      </Link>
      <nav aria-label="Pages">
        {pages.map(({ href, label }) => (
          <Link aria-current={pathname === href ? "page" : undefined} href={href} key={href}>
            {label}
          </Link>
        ))}
      </nav>
    </header>
  );
}
