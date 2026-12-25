import { CAPABLE, type FormDetail, isEditable, type LevelInfo, type Opinion, remarksOf } from "../../model/form";
import type { Signer } from "./Paper";

export interface PaperProps<Form = FormDetail> {
  form: Form;
  draft?: Signer;
}

export function draftOf({ agree, comment, signature, capable }: Opinion, name: string): Signer | undefined {
  const text = comment.trim();
  const confirmed = agree && capable;
  if (!text && !signature && !confirmed) {
    return undefined;
  }
  return { name, signature, comment: remarksOf(text || (agree && "Đồng ý."), confirmed && CAPABLE) };
}

export function levelsOf(form: FormDetail, ...names: string[]): LevelInfo[] {
  return isEditable(form) ? [] : form.levels.filter((level) => names.includes(level.name));
}

export function signersOf(levels: LevelInfo[]): Signer[] {
  return levels
    .filter((level) => level.state === "agreed")
    .map((level) => ({ name: level.person ?? "", comment: remarksOf(level.comment ?? "Đồng ý.", level.note), signature: level.signature }));
}

export function awaits(form: FormDetail, levels: LevelInfo[]): boolean {
  return form.can_approve && levels.some((level) => level.state === "waiting");
}

export function authorOf(form: FormDetail, name: string): Signer[] {
  return isEditable(form) ? [] : [{ name, signature: form.signature }];
}
