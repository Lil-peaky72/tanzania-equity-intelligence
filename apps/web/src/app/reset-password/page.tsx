import type { Metadata } from "next";
import { AuthWorkspace } from "@/features/auth/auth-workspace";

export const metadata: Metadata = { title: "Reset password" };

export default function ResetPasswordPage() {
  return <AuthWorkspace mode="reset" />;
}
