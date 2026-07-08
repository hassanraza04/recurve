import { Dashboard } from "@/app/Dashboard";
import { getDemoMetrics } from "@/lib/metrics";

export default async function Home() {
  const metrics = await getDemoMetrics();

  return <Dashboard metrics={metrics} />;
}
