import type { Metadata } from "next";
import { AuthWorkspace } from "@/features/auth/auth-workspace";

export const metadata: Metadata = { title: "Account profile" };

export default function AccountPage() {
  return <AuthWorkspace mode="profile" />;
}
