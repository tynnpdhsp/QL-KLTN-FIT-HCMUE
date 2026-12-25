import { useState } from "react";
import type { Council, CouncilDetail } from "../../model/council";
import { post } from "../../services/api";
import { dateTime } from "../../utils/format";
import { confirm, toast } from "../feedback";

export function useAssign(onDone: (council: CouncilDetail) => void) {
  const [sending, setSending] = useState(false);

  async function assign(council: Council, outlines: number[]) {
    const question = {
      title: `Gán cho hội đồng ${council.number}?`,
      text: `Hội đồng này đã họp lúc ${dateTime(council.meets_at)}. Gán xong thì không gỡ đề cương ra được.`,
      action: "Gán đề cương",
    };
    if (council.met && !(await confirm(question))) {
      return;
    }
    setSending(true);
    try {
      const saved = await post<CouncilDetail>(`outline-councils/${council.id}/outlines`, { outline_ids: outlines });
      toast.ok(`Đã gán ${outlines.length} đề cương cho hội đồng ${council.number}.`);
      onDone(saved);
    } catch (reason) {
      toast.error((reason as Error).message);
      setSending(false);
    }
  }

  return { assign, sending };
}
