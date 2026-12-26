import { isBallotMinutes } from "../../model/ballot";
import { isTopicChange } from "../../model/change";
import { isExtension } from "../../model/extension";
import { isMinutes, isOutline, isReview } from "../../model/outline";
import { BallotMinutesPaper } from "./BallotMinutesPaper";
import { ExtensionPaper } from "./ExtensionPaper";
import { OutlineMinutesPaper } from "./OutlineMinutesPaper";
import { OutlinePaper } from "./OutlinePaper";
import { OutlineReviewPaper } from "./OutlineReviewPaper";
import { RegistrationPaper } from "./RegistrationPaper";
import type { PaperProps } from "./signers";
import { TopicChangePaper } from "./TopicChangePaper";

export function FormPaper({ form, draft }: PaperProps) {
  if (isTopicChange(form)) {
    return <TopicChangePaper form={form} draft={draft} />;
  }
  if (isExtension(form)) {
    return <ExtensionPaper form={form} draft={draft} />;
  }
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
