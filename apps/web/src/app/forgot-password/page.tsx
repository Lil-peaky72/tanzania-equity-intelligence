import type { Metadata } from "next";
import { AuthWorkspace } from "@/features/auth/auth-workspace";

export const metadata: Metadata = { title: "Recover password" };

export default function ForgotPasswordPage() {
  return <AuthWorkspace mode="recover" />;
}
