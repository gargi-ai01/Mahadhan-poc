import { Suspense } from "react";
import { AdminLoginForm } from "@/components/AdminLoginForm";

export default function AdminLoginPage() {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center px-4 py-16">
      <Suspense fallback={<div className="card p-6">Loading…</div>}>
        <AdminLoginForm />
      </Suspense>
    </main>
  );
}
