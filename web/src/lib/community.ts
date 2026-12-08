import "server-only";
import { getReviewRows } from "@/lib/runs";
import { adminClient } from "@/lib/supabase/admin";
import { UUID_RE } from "@/lib/http";
import type { ReviewRow, Run } from "@/lib/types";

// Public runs are read with the service role, so every query must keep the public and done filters.
export async function getPublicRun(id: string): Promise<{ run: Run; rows: ReviewRow[] } | null> {
  if (!UUID_RE.test(id)) return null;
  const admin = adminClient();
  const { data, error } = await admin.from("runs").select("*").eq("id", id).eq("public", true).eq("status", "done").maybeSingle();
  if (error) throw new Error(`Could not load the run: ${error.message}`);
  if (!data) return null;
  const rows = (await getReviewRows(id, admin)).map((row) => ({ ...row, response: null, error: null }));
  return { run: data as Run, rows };
}
