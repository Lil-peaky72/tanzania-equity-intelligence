import type { Metadata } from "next";
import { AuthWorkspace } from "@/features/auth/auth-workspace";

export const metadata: Metadata = { title: "Create account" };

export default function RegisterPage() {
  return <AuthWorkspace mode="register" />;
}
