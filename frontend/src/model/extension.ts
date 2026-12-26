import type { FormDetail } from "./form";

export type ExtensionForm = FormDetail<{
  reason: string | null;
  months: number;
  until: string;
  deadline: { due_at: string | null; locked: boolean };
}>;

export interface ExtensionState {
  form: ExtensionForm | null;
  refusal: string | null;
}

export function isExtension(form: FormDetail): form is ExtensionForm {
  return form.kind === "extension_request";
}
