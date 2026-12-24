interface Props {
  short?: "phone" | "always";
  school?: string;
}

export function Brand({ short, school }: Props) {
  return (
    <span className="flex min-w-0 items-center gap-3.5 leading-snug text-brand">
      <img src="/logo.png" alt="" className="h-10 shrink-0 xl:h-12" />
      <span className="min-w-0">
        {short && (
          <strong className={`font-semibold ${short === "phone" ? "block sm:hidden" : "block"}`}>
            KLTN <span className="whitespace-nowrap">FIT-HCMUE</span>
          </strong>
        )}
        {short !== "always" && (
          <strong className={`font-semibold text-balance ${short ? "hidden sm:block" : "block"}`}>Khoa Công&nbsp;nghệ Thông&nbsp;tin</strong>
        )}
        {school && (
          <span className={`text-sm font-medium ${school}`}>
            Trường Đại học Sư phạm <span className="whitespace-nowrap">Thành phố Hồ Chí Minh</span>
          </span>
        )}
      </span>
    </span>
  );
}
