const ADDRESS = /(https?:\/\/[^\s<>"]*[^\s<>".,;:!?)])/;

/** Chữ người dùng nhập, đường dẫn trong đó bấm vào được. */
export function Linked({ text }: { text: string }) {
  return text.split(ADDRESS).map((part, index) =>
    index % 2 === 1 ? (
      <a key={index} href={part} target="_blank" rel="noreferrer" className="break-all text-link hover:underline">
        {part}
      </a>
    ) : (
      part
    ),
  );
}
