import { isBallotMinutes } from "../../model/ballot";
import { isMinutes, isOutline, isReview } from "../../model/outline";
import { BallotMinutesPaper } from "./BallotMinutesPaper";
import { OutlineMinutesPaper } from "./OutlineMinutesPaper";
import { OutlinePaper } from "./OutlinePaper";
import { OutlineReviewPaper } from "./OutlineReviewPaper";
import { RegistrationPaper } from "./RegistrationPaper";
import type { PaperProps } from "./signers";

export function FormPaper({ form, draft }: PaperProps) {
  if (isOutline(form)) {
    return <OutlinePaper form={form} draft={draft} />;
  }
  if (isMinutes(form)) {
    return <OutlineMinutesPaper form={form} draft={draft} />;
  }
  if (isReview(form)) {
    return <OutlineReviewPaper form={form} />;
  }
  if (isBallotMinutes(form)) {
    return <BallotMinutesPaper form={form} draft={draft} />;
  }
  return <RegistrationPaper form={form} draft={draft} />;
}
