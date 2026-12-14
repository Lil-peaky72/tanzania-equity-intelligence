import type { Metadata } from "next";
import { AuthWorkspace } from "@/features/auth/auth-workspace";

export const metadata: Metadata = { title: "Sign in" };

export default function LoginPage() {
  return <AuthWorkspace mode="login" />;
}
