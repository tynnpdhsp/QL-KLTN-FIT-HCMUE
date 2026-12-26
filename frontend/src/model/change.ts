import type { FormDetail } from "./form";

export type ChangeForm = FormDetail<{ new_title: string | null; new_description: string | null }>;

export interface EarlierChange {
  id: number;
  old_title: string;
  new_title: string;
  completed_at: string;
}

export interface ChangeState {
  form: ChangeForm | null;
  blank: ChangeForm | null;
  earlier: EarlierChange[];
}

export const MAX_TITLE = 500;

export function earlierOf({ id, topic, content, levels }: ChangeForm): EarlierChange {
  return { id: id ?? 0, old_title: topic.title, new_title: content.new_title ?? "", completed_at: levels.at(-1)?.at ?? "" };
}

export function isTopicChange(form: FormDetail): form is ChangeForm {
  return form.kind === "topic_change";
}

export function changeErrors(form: ChangeForm, title: string, description: string): { title?: string; description?: string } {
  const [newTitle, newDescription] = [title.trim(), description.trim()];
  if (!newTitle) {
    return { title: "Hãy nhập tên đề tài mới.", description: newDescription ? undefined : "Hãy nhập mô tả đề tài mới." };
  }
  if (newTitle.length > MAX_TITLE) {
    return { title: `Tên đề tài dài tối đa ${MAX_TITLE} ký tự.` };
  }
  if (!newDescription) {
    return { description: "Hãy nhập mô tả đề tài mới." };
  }
  const same = newTitle === form.topic.title && newDescription === form.topic.description;
  return same ? { title: "Tên và mô tả mới giống đề tài hiện tại." } : {};
}
