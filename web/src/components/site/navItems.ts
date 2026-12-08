export type NavItem = { href: string; label: string };

const pub: NavItem[] = [
  { href: "/results", label: "Results" },
  { href: "/benchmark", label: "Benchmark" },
  { href: "/leaderboard", label: "Leaderboard" },
  { href: "/community", label: "Community" },
  { href: "/docs", label: "Docs" },
];

export const navItems = (signedIn: boolean): NavItem[] =>
  signedIn ? [{ href: "/app", label: "Runs" }, { href: "/app/keys", label: "Keys" }, ...pub] : pub;
