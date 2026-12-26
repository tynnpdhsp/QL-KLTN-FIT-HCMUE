import type { ReactNode } from "react";

export function Paper({ title, children }: { title: ReactNode; children: ReactNode }) {
  const rule = "after:mx-auto after:mt-1 after:block after:border-b after:border-current";
  return (
    <div className="@container min-w-0">
      <article className="paper">
        <header className="grid gap-x-4 gap-y-3 text-center text-[0.94em] leading-tight @lg:grid-cols-[1fr_1.2fr]">
          <p className={`${rule} after:w-36`}>
            BỘ GIÁO DỤC VÀ ĐÀO TẠO
            <b className="block">
              TRƯỜNG ĐẠI HỌC SƯ PHẠM
              <br />
              THÀNH PHỐ HỒ CHÍ MINH
            </b>
          </p>
          <p className={`${rule} font-bold after:w-40`}>
            CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM
            <br />
            Độc lập – Tự do – Hạnh phúc
          </p>
        </header>
        <h2 className="mt-[1.1em] mb-[0.7em] text-center text-[1.14em] font-bold text-balance">{title}</h2>
        {children}
      </article>
    </div>
  );
}

export function Line({ indent, children }: { indent?: boolean; children: ReactNode }) {
  return <p className={`paper-line ${indent ? "ml-[2em]" : ""}`}>{children}</p>;
}

export function Pair({ children }: { children: ReactNode }) {
  return <div className="grid @lg:grid-cols-2">{children}</div>;
}

export function Text({ indent, children }: { indent?: boolean; children: ReactNode }) {
  return <p className={`mt-[0.32em] whitespace-pre-line ${indent ? "ml-[2em]" : ""}`}>{children}</p>;
}

export function SignedDay({ children }: { children: ReactNode }) {
  return <p className="mt-[0.9em] text-right italic">Thành phố Hồ Chí Minh, ngày {children}</p>;
}

export interface Signer {
  name: string;
  comment?: string;
  signature: string | null;
}

function Signed({ signer, silent }: { signer: Signer; silent?: boolean }) {
  return (
    <div className="mt-1">
      {!silent && signer.comment && <p className="whitespace-pre-line">{signer.comment}</p>}
      {signer.signature && (
        <img src={signer.signature} alt={`Chữ ký của ${signer.name}`} className="mx-auto my-0.5 max-h-[3.2em] max-w-[7em]" />
      )}
      <p>{signer.name}</p>
    </div>
  );
}

interface CellProps {
  title: string;
  note?: string;
  signers: Signer[];
  active?: boolean;
  draft?: Signer;
  silent?: boolean;
}

export function SignCell({ title, note = "(kí tên, ghi rõ họ và tên)", signers, active, draft, silent }: CellProps) {
  return (
    <div className={`rounded-control px-2 py-1.5 text-center ${active ? "bg-[#fff4d2]" : ""}`}>
      <b>{title}</b>
      <i className="block text-[0.92em]">{note}</i>
      {signers.map((signer) => (
        <Signed key={signer.name} signer={signer} silent={silent} />
      ))}
      {active && <div className="flow-root min-h-[8em]">{draft && <Signed signer={draft} silent={silent} />}</div>}
    </div>
  );
}

export function SignGrid({ children }: { children: ReactNode }) {
  return <div className="mt-1 grid gap-x-4 gap-y-3 @lg:grid-cols-2">{children}</div>;
}
