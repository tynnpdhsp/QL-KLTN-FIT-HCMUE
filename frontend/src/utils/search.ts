function plain(text: string): string {
  return text
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .replace(/đ/gi, "d")
    .toLowerCase();
}

export function matches(text: string, query: string): boolean {
  const target = plain(text);
  return plain(query)
    .split(/\s+/)
    .every((word) => target.includes(word));
}
