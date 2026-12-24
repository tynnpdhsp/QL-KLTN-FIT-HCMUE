import { type FormDetail, isEditable, type LevelInfo, type Opinion } from "../../model/form";
import type { Signer } from "./Paper";

export interface PaperProps<Form = FormDetail> {
  form: Form;
  draft?: Signer;
}

export function draftOf({ agree, comment, signature }: Opinion, name: string): Signer | undefined {
  const text = comment.trim();
  if (!text && !signature) {
    return undefined;
  }
  return { name, signature, comment: text || (agree ? "Đồng ý." : undefined) };
}

export function levelsOf(form: FormDetail, ...names: string[]): LevelInfo[] {
  return isEditable(form) ? [] : form.levels.filter((level) => names.includes(level.name));
}

export function signersOf(levels: LevelInfo[]): Signer[] {
  return levels
    .filter((level) => level.state === "agreed")
    .map((level) => ({ name: level.person ?? "", comment: level.comment ?? "Đồng ý.", signature: level.signature }));
}

export function awaits(form: FormDetail, levels: LevelInfo[]): boolean {
  return form.can_approve && levels.some((level) => level.state === "waiting");
}

export function authorOf(form: FormDetail, name: string): Signer[] {
  return isEditable(form) ? [] : [{ name, signature: form.signature }];
}
