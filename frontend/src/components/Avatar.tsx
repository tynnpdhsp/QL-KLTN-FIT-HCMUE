const COLORS = ["#2f6f8a", "#a8562a", "#8a4a6b", "#4f7a3a", "#96601a", "#93453b"];

function initials(name: string): string {
  return name
    .split(" ")
    .slice(-2)
    .map((word) => word[0])
    .join("");
}

export function Avatar({ name, large }: { name: string; large?: boolean }) {
  const sum = [...name].reduce((total, letter) => total + letter.charCodeAt(0), 0);
  return (
    <span
      aria-hidden="true"
      style={{ background: COLORS[sum % COLORS.length] }}
      className={`flex shrink-0 items-center justify-center rounded-full font-semibold text-white ${large ? "size-12 text-base" : "size-10 text-sm"}`}
    >
      {initials(name)}
    </span>
  );
}
