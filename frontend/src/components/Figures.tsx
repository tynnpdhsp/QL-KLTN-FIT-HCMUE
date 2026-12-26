import { Link } from "react-router";

export interface Figure {
  label: string;
  value: string;
  note?: string;
  path?: string | null;
}

interface Props {
  items: Figure[];
  label: string;
  titled?: boolean;
}

export function Figures({ items, label, titled }: Props) {
  const list = (
    <ul aria-label={label} className="divide-line-soft max-md:divide-y md:grid md:auto-cols-fr md:grid-flow-col md:divide-x">
      {items.map((item) => {
        const look = "group flex h-full flex-row-reverse items-center justify-between gap-4 px-4.5 py-3 md:block md:px-6 md:py-4.5";
        const content = (
          <>
            <span className="block text-[22px] leading-tight font-semibold whitespace-nowrap">{item.value}</span>
            <span className="block min-w-0">
              <span className={`block ${item.path ? "group-hover:text-primary group-hover:underline" : ""}`}>{item.label}</span>
              {item.note && <span className="block text-[15px] text-soft">{item.note}</span>}
            </span>
          </>
        );
        return (
          <li key={item.label}>
            {item.path ? (
              <Link to={item.path} className={look}>
                {content}
              </Link>
            ) : (
              <div className={look}>{content}</div>
            )}
          </li>
        );
      })}
    </ul>
  );
  if (!titled) {
    return list;
  }
  return (
    <>
      <h2 className="border-b border-line-soft px-4.5 py-3 text-lg font-semibold md:px-6">{label}</h2>
      {list}
    </>
  );
}
