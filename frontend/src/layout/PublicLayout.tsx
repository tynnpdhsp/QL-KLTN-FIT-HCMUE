import type { ReactNode } from "react";
import { Brand } from "../components/Brand";

export function PublicLayout({ title, note, children }: { title: string; note?: ReactNode; children: ReactNode }) {
  return (
    <main className="grid min-h-dvh lg:grid-cols-[1.62fr_1fr]">
      <section className="photo-tall hidden flex-col justify-end p-14 lg:flex">
        <p className="text-[44px] leading-[1.18] font-bold tracking-[-0.02em]">
          Hệ thống quản lý
          <br />
          khóa luận tốt nghiệp
        </p>
      </section>
      <section className="flex flex-col items-center px-5 py-9">
        <div className="w-full max-w-[400px]">
          <Brand school="block" />
        </div>
        <div className="my-auto w-full max-w-[400px] py-10">
          <h1 className="text-3xl leading-tight font-bold tracking-[-0.01em]">{title}</h1>
          {note && <p className="mt-2 text-soft">{note}</p>}
          <div className="mt-6">{children}</div>
        </div>
      </section>
    </main>
  );
}
